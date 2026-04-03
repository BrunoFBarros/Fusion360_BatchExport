import adsk.core, adsk.fusion, traceback, os, json

app      = adsk.core.Application.get()
ui       = app.userInterface
handlers = []

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'settings.json')

_export_queue = []


def _load_settings():
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, 'r') as f:
                return json.load(f)
    except: pass
    return {'outputFolder': ''}

def _save_settings(s):
    try:
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(s, f)
    except: pass


class CommandCreated(adsk.core.CommandCreatedEventHandler):
    def __init__(self): super().__init__()
    def notify(self, args):
        try:
            global _export_queue
            _export_queue = []

            cmd = args.command
            cmd.isRepeatable = True
            cmd.setDialogMinimumSize(320, 540)
            inputs = cmd.commandInputs
            s = _load_settings()

            design = adsk.fusion.Design.cast(app.activeProduct)
            if not design:
                ui.messageBox('No active Fusion 360 design. Open or create one first.'); return

            sel = inputs.addSelectionInput('bodySel', 'Select bodies', 'Click bodies in the workspace')
            sel.addSelectionFilter('SolidBodies')
            sel.setSelectionLimits(0, 0)

            inputs.addBoolValueInput('addSelected', '+ Add selected to queue', False, '', False)
            inputs.addBoolValueInput('addVisible',  '👁  Add all visible to queue', False, '', False)

            inputs.addSeparatorCommandInput('sep1')

            inputs.addTextBoxCommandInput('queueDisplay', 'Queue', '(empty)', 6, True)
            inputs.addBoolValueInput('clearQueue', '× Clear queue', False, '', False)

            inputs.addSeparatorCommandInput('sep2')

            inputs.addStringValueInput('baseName', 'Base name (STL)', 'body')
            inputs.addTextBoxCommandInput('nameHint', '', '→ body_1.stl, body_2.stl, ...', 1, True)

            inputs.addSeparatorCommandInput('sep3')

            saved = s.get('outputFolder', '')
            inputs.addTextBoxCommandInput('folderDisplay', 'Output folder',
                saved if saved else '(not set)', 1, True)
            inputs.addBoolValueInput('pickFolder', 'Choose folder...', False, '', False)

            inputs.addSeparatorCommandInput('sep4')

            inputs.addBoolValueInput('exportSTL',  '▶  Export queue as STL (individual files)', False, '', False)
            inputs.addBoolValueInput('exportSTEP', '▶  Export queue as STEP (single file)',     False, '', False)

            for h, evt in [
                (InputChanged(),    cmd.inputChanged),
                (Execute(),         cmd.execute),
                (Destroy(),         cmd.destroy),
                (SelectionChanged(), cmd.selectionEvent),
                (ValidateInputs(),  cmd.validateInputs),
            ]:
                evt.add(h); handlers.append(h)

        except:
            ui.messageBox(traceback.format_exc())


class SelectionChanged(adsk.core.SelectionEventHandler):
    def __init__(self): super().__init__()
    def notify(self, args):
        try:
            _update_queue_display(args.firingEvent.sender.commandInputs)
        except: pass


_pending = None

class InputChanged(adsk.core.InputChangedEventHandler):
    def __init__(self): super().__init__()
    def notify(self, args):
        global _pending, _export_queue
        try:
            changed = args.input
            inputs  = args.inputs

            if changed.id == 'addSelected':
                sel = inputs.itemById('bodySel')
                for i in range(sel.selectionCount):
                    body = sel.selection(i).entity
                    if not any(b.entityToken == body.entityToken for b in _export_queue):
                        _export_queue.append(body)
                sel.clearSelection()
                _update_queue_display(inputs)

            elif changed.id == 'addVisible':
                design = adsk.fusion.Design.cast(app.activeProduct)
                bodies = design.rootComponent.bRepBodies
                for i in range(bodies.count):
                    b = bodies.item(i)
                    if b.isVisible and not any(x.entityToken == b.entityToken for x in _export_queue):
                        _export_queue.append(b)
                _update_queue_display(inputs)

            elif changed.id == 'clearQueue':
                _export_queue = []
                _update_queue_display(inputs)

            elif changed.id == 'pickFolder':
                dlg = ui.createFolderDialog()
                dlg.title = 'Select output folder'
                if dlg.showDialog() == adsk.core.DialogResults.DialogOK:
                    folder = dlg.folder
                    inputs.itemById('folderDisplay').text = folder
                    s = _load_settings(); s['outputFolder'] = folder; _save_settings(s)

            elif changed.id in ('exportSTL', 'exportSTEP'):
                _pending = changed.id
                args.input.parentCommand.doExecute(False)

        except:
            ui.messageBox(traceback.format_exc())


class ValidateInputs(adsk.core.ValidateInputsEventHandler):
    def __init__(self): super().__init__()
    def notify(self, args): args.areInputsValid = True


class Execute(adsk.core.CommandEventHandler):
    def __init__(self): super().__init__()
    def notify(self, args):
        global _pending
        try:
            if not _pending: return
            inputs = args.command.commandInputs

            if not _export_queue:
                ui.messageBox('Queue is empty. Add bodies first.'); return

            folder = inputs.itemById('folderDisplay').text.strip()
            if folder in ('(not set)', ''):
                dlg = ui.createFolderDialog()
                dlg.title = 'Select output folder'
                if dlg.showDialog() != adsk.core.DialogResults.DialogOK:
                    _pending = None; return
                folder = dlg.folder
                inputs.itemById('folderDisplay').text = folder
                s = _load_settings(); s['outputFolder'] = folder; _save_settings(s)

            design    = adsk.fusion.Design.cast(app.activeProduct)
            exportMgr = design.exportManager
            base      = inputs.itemById('baseName').value.strip() or 'body'

            if _pending == 'exportSTL':
                for i, body in enumerate(_export_queue):
                    path = os.path.join(folder, f'{base}_{i + 1}.stl')
                    opts = exportMgr.createSTLExportOptions(body, path)
                    opts.sendToPrintUtility = False
                    exportMgr.execute(opts)
                ui.messageBox(f'✓ {len(_export_queue)} STL file(s) exported to:\n{folder}')

            elif _pending == 'exportSTEP':
                path = os.path.join(folder, f'{base}.step')
                opts = exportMgr.createSTEPExportOptions(path, design.rootComponent)
                exportMgr.execute(opts)
                ui.messageBox(f'✓ STEP exported to:\n{path}')

        except:
            ui.messageBox(traceback.format_exc())
        finally:
            _pending = None


class Destroy(adsk.core.CommandEventHandler):
    def __init__(self): super().__init__()
    def notify(self, args): pass


def _update_queue_display(inputs):
    try:
        qd = inputs.itemById('queueDisplay')
        if not qd: return
        qd.text = '(empty)' if not _export_queue else '\n'.join(
            f'{i + 1}.  {b.name}' for i, b in enumerate(_export_queue)
        )
    except: pass


def run(context):
    try:
        old = ui.commandDefinitions.itemById('fusionBatchExportCmd')
        if old: old.deleteMe()

        cmdDef = ui.commandDefinitions.addButtonDefinition(
            'fusionBatchExportCmd',
            'Batch Export',
            'Export bodies to STL or STEP',
        )

        onCreated = CommandCreated()
        cmdDef.commandCreated.add(onCreated)
        handlers.append(onCreated)

        for panel_id in ['SolidMakePanel', 'SolidScriptsAddinsPanel']:
            panel = ui.allToolbarPanels.itemById(panel_id)
            if panel and not panel.controls.itemById('fusionBatchExportCmd'):
                panel.controls.addCommand(cmdDef)

    except:
        ui.messageBox(traceback.format_exc())


def stop(context):
    try:
        for panel_id in ['SolidMakePanel', 'SolidScriptsAddinsPanel']:
            panel = ui.allToolbarPanels.itemById(panel_id)
            if panel:
                ctrl = panel.controls.itemById('fusionBatchExportCmd')
                if ctrl: ctrl.deleteMe()

        cmd = ui.commandDefinitions.itemById('fusionBatchExportCmd')
        if cmd: cmd.deleteMe()
    except:
        ui.messageBox(traceback.format_exc())
