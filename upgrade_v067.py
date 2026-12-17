from pathlib import Path
import re
import yaml

source = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s, original = source.read_text(), project.read_text()
for anchor in ['Text("Silent • V0.6.6")',
               'static func launchFloatingV066()',
               'static func toggleLiveHybridFromShortcut()',
               'static func resetLiveHybridFromShortcut()',
               'static func checkpointLiveHybridFromShortcut()',
               'static func recordLiveLapV063()']:
    if s.count(anchor) != 1:
        raise SystemExit('Unexpected V0.6.6 source anchor: ' + anchor)

t = original
for a,b in [("MARKETING_VERSION: '0.6.6'", "MARKETING_VERSION: '0.6.7'"),
            ("CURRENT_PROJECT_VERSION: '20'", "CURRENT_PROJECT_VERSION: '21'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected V0.6.6 project version: ' + a)
    t = t.replace(a,b,1)
spec = yaml.safe_load(t)
targets = spec['targets']
app = targets['TalkTimer']
if app.get('type') != 'application' or app.get('platform') != 'iOS':
    raise SystemExit('Expected the existing iOS TalkTimer app target')
name = 'TalkTimerControls'
folder = Path('NativeControls')
if name in targets or folder.exists():
    raise SystemExit('Native Controls target already exists')

def settings_for(container, config='Release'):
    settings = container.get('settings', {}) or {}
    if 'base' in settings or 'configs' in settings or 'groups' in settings:
        base = dict(settings.get('base', {}) or {})
        base.update((settings.get('configs', {}) or {}).get(config, {}) or {})
        return base
    return dict(settings)

settings = settings_for(spec)
settings.update(settings_for(app))
bundle = settings.get('PRODUCT_BUNDLE_IDENTIFIER')
if not bundle:
    prefix = (spec.get('options') or {}).get('bundleIdPrefix')
    if prefix:
        bundle = str(prefix) + '.TalkTimer'
if not isinstance(bundle, str):
    raise SystemExit('Cannot determine the existing app bundle identifier; no files changed')
bundle = bundle.replace('$(PRODUCT_NAME:rfc1034identifier)', 'TalkTimer').replace('$(PRODUCT_NAME)', 'TalkTimer').replace('$(TARGET_NAME)', 'TalkTimer')
if not re.fullmatch(r'[A-Za-z0-9.-]+', bundle):
    raise SystemExit('Unresolved app bundle identifier: ' + bundle)

sources = app.get('sources')
if isinstance(sources, str):
    sources = [sources]
if not isinstance(sources, list):
    raise SystemExit('Expected explicit app source paths')
for entry in sources:
    path = entry if isinstance(entry, str) else entry.get('path', '')
    if path in ('', '.', './'):
        raise SystemExit('App sources include project root; cannot isolate extension safely')
app['sources'] = sources + ['NativeControls/Shared']
dependencies = app.get('dependencies') or []
if not isinstance(dependencies, list):
    raise SystemExit('Unexpected app dependency structure')
app['dependencies'] = dependencies + [{'target': name, 'embed': True}]

targets[name] = {
    'type': 'app-extension',
    'platform': 'iOS',
    'deploymentTarget': '27.0',
    'sources': ['NativeControls/Shared', 'NativeControls/Extension'],
    'info': {
        'path': 'NativeControls/Info.plist',
        'properties': {
            'CFBundleDisplayName': 'Talk Timer Controls',
            'CFBundleVersion': '$(CURRENT_PROJECT_VERSION)',
            'CFBundleShortVersionString': '$(MARKETING_VERSION)',
            'NSExtension': {'NSExtensionPointIdentifier': 'com.apple.widgetkit-extension'},
        }
    },
    'settings': {
        'base': {
            'PRODUCT_BUNDLE_IDENTIFIER': bundle + '.Controls',
            'PRODUCT_NAME': 'TalkTimerControls',
            'MARKETING_VERSION': '0.6.7',
            'CURRENT_PROJECT_VERSION': '21',
            'INFOPLIST_FILE': 'NativeControls/Info.plist',
            'GENERATE_INFOPLIST_FILE': 'NO',
            'APPLICATION_EXTENSION_API_ONLY': 'YES',
            'SKIP_INSTALL': 'YES',
            'CODE_SIGN_ENTITLEMENTS': '',
            'ASSETCATALOG_COMPILER_APPICON_NAME': '',
            'SWIFT_ACTIVE_COMPILATION_CONDITIONS': '$(inherited) TALK_TIMER_CONTROL_EXTENSION',
        }
    }
}
for target in (app, targets[name]):
    props = target['info']['properties']
    props['CFBundleVersion'] = '21'
    props['CFBundleShortVersionString'] = '0.6.7'
# Extend without changing any existing app settings, schemes, or bundle ID.
class ProjectDumper(yaml.SafeDumper):
    pass
def quoted_strings(dumper, value):
    # Keep version fields quoted for later upgrade script anchors.
    style = "'" if value in ('0.6.7', '21') else None
    return dumper.represent_scalar('tag:yaml.org,2002:str', value, style=style)
ProjectDumper.add_representer(str, quoted_strings)
final_project = yaml.dump(spec, Dumper=ProjectDumper, sort_keys=False, allow_unicode=True, width=120)
assert yaml.safe_load(final_project) == spec

shared = r'''import AppIntents
import Foundation

// All intents are compiled into both targets for discovery. On iPadOS 27
// the runtime is explicitly restricted to the existing app process.
// The extension branch fails closed, never creates a second timer.
@available(iOS 27.0, *)
private enum NativeControlRoutingErrorV067: LocalizedError {
    case wrongProcess
    var errorDescription: String? {
        "The control could not reach the live Talk Timer. Use your existing shortcut instead."
    }
}
'''
# Separate semantic actions and unambiguous symbols. Four background controls
# reuse the already device-tested live-model checks and operations.
controls = [
    ('Launch', 'Launch Floating Timer', 'timer', 'Open the Hybrid floating timer without starting the clock.', 'try await NativeControlBridgeV067.launch()', True),
    ('Toggle', 'Start / Pause', 'playpause.fill', 'Start, pause or resume the active Hybrid timer.', 'try NativeControlBridgeV067.toggle()', False),
    ('Reset', 'Reset Timer', 'arrow.counterclockwise', 'Reset the active floating timer and leave it paused.', 'try NativeControlBridgeV067.reset()', False),
    ('Checkpoint', 'Record Checkpoint', 'flag.fill', 'Record a checkpoint without stopping the timer.', 'try NativeControlBridgeV067.checkpoint()', False),
    ('Lap', 'Record Lap', 'stopwatch.fill', 'Record a lap without stopping the total timer.', 'try NativeControlBridgeV067.lap()', False),
]
widgets = 'import AppIntents\nimport SwiftUI\nimport WidgetKit\n\n'
bundle_widgets = []
for key,title,symbol,description,call,foreground in controls:
    intent = f'Native{key}IntentV067'
    widget = f'TalkTimer{key}ControlV067'
    mode = '.foreground(.immediate)' if foreground else '.background'
    opens = 'true' if foreground else 'false'
    shared += f'''
@available(iOS 27.0, *)
struct {intent}: AppIntent {{
    static var title: LocalizedStringResource = "{title}"
    static var description = IntentDescription("{description}")
    static var allowedExecutionTargets: IntentExecutionTargets {{ .main }}
    static var supportedModes: IntentModes {{ [{mode}] }}
    static var openAppWhenRun: Bool = {opens}

    @MainActor func perform() async throws -> some IntentResult {{
        #if TALK_TIMER_CONTROL_EXTENSION
        try {{ () throws -> Void in
            throw NativeControlRoutingErrorV067.wrongProcess
        }}()
        #else
        {call}
        #endif
        return .result()
    }}
}}
'''
    widgets += f'''
struct {widget}: ControlWidget {{
    var body: some ControlWidgetConfiguration {{
        StaticControlConfiguration(kind: "talktimer.native.{key.lower()}.v1") {{
            ControlWidgetButton(action: {intent}()) {{
                Label("{title}", systemImage: "{symbol}")
            }}
        }}
        .displayName("{title}")
        .description("{description}")
    }}
}}
'''
    bundle_widgets.append('        ' + widget + '()')
widgets += '\n@main\nstruct TalkTimerControlsBundleV067: WidgetBundle {\n    var body: some Widget {\n' + '\n'.join(bundle_widgets) + '\n    }\n}\n'

(folder/'Shared').mkdir(parents=True)
(folder/'Extension').mkdir()
(folder/'Shared'/'NativeControlIntentsV067.swift').write_text(shared)
(folder/'Extension'/'TalkTimerControlsV067.swift').write_text(widgets)
bridge = r'''
// Keep access to the existing clock in its original source file.
// Shared intents expose no mutable timer or persistent command queue.
@MainActor
enum NativeControlBridgeV067 {
    static func launch() async throws { try await TimerModel.launchFloatingV066() }
    static func toggle() throws { try TimerModel.toggleLiveHybridFromShortcut() }
    static func reset() throws { try TimerModel.resetLiveHybridFromShortcut() }
    static func checkpoint() throws { try TimerModel.checkpointLiveHybridFromShortcut() }
    static func lap() throws { try TimerModel.recordLiveLapV063() }
}
'''
source.write_text(s.replace('Text("Silent • V0.6.6")', 'Text("Silent • V0.6.7")', 1) + bridge)
project.write_text(final_project)
print('Applied V0.6.7: five native Control Center controls; existing shortcuts retained')
