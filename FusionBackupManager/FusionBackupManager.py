"""Local Fusion export adapted from bencarlson/FusionExporter."""
import csv
import re
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
def clean(s):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', s).rstrip(' .') or '_'
    return '_' + s if re.match(r'^(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(\.|$)', s, re.I) else s

def unique(folder, name, ext):
    path = folder / (name + ext)
    i = 1
    while path.exists():
        i += 1
        path = folder / (name + ' (' + str(i) + ')' + ext)
    return path


class StopBackup(Exception):
    pass


def inspect_archive(path):
    with zipfile.ZipFile(path) as archive:
        if not any(entry.file_size and not entry.is_dir() for entry in archive.infolist()):
            raise ValueError('Empty archive')
        if archive.testzip():
            raise ValueError('CRC failure')
    suffix = path.suffix.lower()
    if suffix not in ('.f3d', '.f3z'):
        raise ValueError('Unexpected archive extension')
    return suffix


def save_output(stage, folder, name, fmt, linked, log):
    files = list(stage.iterdir())
    if len(files) != 1 or not files[0].is_file() or not files[0].stat().st_size:
        raise ValueError('Missing, empty or ambiguous output')
    source = files[0]
    suffix = source.suffix.lower()
    status = 'saved'
    if fmt in ('f3d', 'f3z'):
        suffix = inspect_archive(source)
        if linked or suffix == '.f3z':
            status = 'INCOMPLETE'
    elif suffix != '.' + fmt:
        raise ValueError('Unexpected output extension')
    target = unique(folder, name, suffix)
    with target.open('xb') as output:
        try:
            with source.open('rb') as stream:
                shutil.copyfileobj(stream, output)
        except Exception:
            log('ERROR', target, 'Partial copy')
            raise
    if fmt in ('f3d', 'f3z'):
        inspect_archive(target)
    log(status, target, 'Requested ' + fmt + ', received ' + source.name)


def export_file(app, item, folder, log):
    import adsk.fusion
    import adsk.drawing
    fmt = item.fileExtension.lower().lstrip('.')
    if not re.fullmatch('[a-z0-9_]+', fmt):
        raise ValueError('Invalid extension')
    name = item.name
    if name.lower().endswith('.' + fmt):
        name = name[:-len(fmt)-1]
    name = clean(name)
    if fmt not in ('f3d', 'f2d'):
        with TemporaryDirectory(dir=folder) as tmp:
            if not item.download(str(Path(tmp) / ('export.' + fmt)), None):
                raise RuntimeError('Download failed')
            save_output(Path(tmp), folder, name, fmt, fmt == 'f3z', log)
        return

    linked = fmt == 'f3d' and item.hasChildReferences
    if linked:
        log('INCOMPLETE', folder, 'Linked assembly requires restore check')
        try:
            log('dependencies', folder, 'Outdated: ' + str(item.hasOutofDateChildReferences))
            for child in item.childReferences:
                log('reference', folder, f'{child.parentProject.name}/{child.parentFolder.name}/{child.name} v{child.versionNumber} complete={child.isComplete}')
        except Exception as exc:
            log('ERROR', folder, str(exc))

    before = list(app.documents)
    for doc in before:
        if doc.isSaved and doc.dataFile and doc.dataFile.id == item.id:
            log('SKIPPED', folder, 'Already open')
            return
    doc = app.documents.open(item)
    if not doc or doc in before:
        raise StopBackup('Could not establish ownership of opened document')
    try:
        if doc.isModified or not doc.activate() or doc.dataFile.versionNumber != item.versionNumber:
            raise ValueError('Modified, inactive or wrong version')
        if fmt == 'f2d':
            manager = adsk.drawing.Drawing.cast(app.activeProduct).exportManager
            formats = ['pdf', 'dwg']
        else:
            manager = adsk.fusion.FusionDocument.cast(doc).design.exportManager
            formats = ['f3z' if linked else 'f3d']
        for kind in formats:
            try:
                with TemporaryDirectory(dir=folder) as tmp:
                    path = str(Path(tmp) / ('export.' + kind))
                    method = 'FusionArchive' if fmt == 'f3d' else kind.upper()
                    options = getattr(manager, 'create' + method + 'ExportOptions')(path)
                    if not manager.execute(options):
                        raise RuntimeError('Export failed')
                    save_output(Path(tmp), folder, name, kind, linked, log)
            except Exception as exc:
                log('ERROR', folder, kind + ' ' + str(exc))
    finally:
        try:
            if doc.isValid and (doc.isModified or not doc.close(False)):
                raise StopBackup('Document left open for review')
        except Exception as exc:
            raise StopBackup(str(exc)) from exc


def run(context):
    import adsk.core as core
    app = core.Application.get()
    ui = app.userInterface
    original = app.activeDocument
    try:
        hub = app.data.activeHub
        hub_id = hub.id
        if ui.messageBox('Export all accessible projects in ' + hub.name + '?',
                         'Fusion Backup Manager', core.MessageBoxButtonTypes.YesNoButtonType
                         ) != core.DialogResults.DialogYes:
            return
        dialog = ui.createFolderDialog()
        dialog.title = 'Choose a private backup destination'
        if dialog.showDialog() != core.DialogResults.DialogOK:
            return
        root = unique(Path(dialog.folder), datetime.now().strftime('Backup %Y%m%d-%H%M%S'), '')
        root.mkdir()
        issues = 0
        with (root / 'report.csv').open('x', encoding='utf-8-sig', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(['status', 'path', 'source', 'details'])

            def record(status, path, source='', details=''):
                nonlocal issues
                if status in ('INCOMPLETE', 'SKIPPED', 'ERROR'):
                    issues += 1
                row = map(str, (status, path.relative_to(root), source, details))
                writer.writerow(["'" + x if x.lstrip().startswith(('=', '+', '-', '@')) else x for x in row])
                handle.flush()

            def check():
                if app.data.activeHub.id != hub_id:
                    raise StopBackup('Active hub changed')

            def visit(node, parent, project=False):
                check()
                path = unique(parent, clean(node.name), '')
                try:
                    path.mkdir()
                    folder = node.rootFolder if project else node
                    record('folder', path, node.name)
                    for item in folder.dataFiles:
                        check()
                        try:
                            record('item', path, item.name, item.versionNumber)
                            export_file(app, item, path, lambda s, p, d: record(s, p, item.name, d))
                        except StopBackup:
                            raise
                        except Exception as exc:
                            record('ERROR', path, item.name, exc)
                        adsk.doEvents()
                    for child in folder.dataFolders:
                        visit(child, path)
                except StopBackup:
                    raise
                except Exception as exc:
                    record('ERROR', path, node.name, exc)

            try:
                check()
                for project in app.data.dataProjects:
                    visit(project, root, True)
                record('finished', root)
            except Exception as exc:
                record('ERROR', root, 'Stopped', exc)
                raise
        ui.messageBox(f'{issues} report rows need review. See {root / "report.csv"}')
    except Exception as exc:
        ui.messageBox('Backup stopped. ' + str(exc))
    finally:
        if original and original.isValid:
            original.activate()
