from pathlib import Path

source = Path('Sources/TalkTimer.swift')
project = Path('project.yml')
s = source.read_text()
t = project.read_text()

def change(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.5.5 baseline: ' + a[:120])
    s = s.replace(a, b, 1)

# New preference key deliberately defaults to the unobstructed V0.5.4 style,
# even when the V0.5.5 full-controls preference was previously enabled.
change('UserDefaults.standard.object(forKey: "hybridPlaybackControls") as? Bool ?? true',
       'UserDefaults.standard.object(forKey: "hybridPlaybackControlsV057") as? Bool ?? false')
change('UserDefaults.standard.set(enabled, forKey: "hybridPlaybackControls")',
       'UserDefaults.standard.set(enabled, forKey: "hybridPlaybackControlsV057")')
change('''        if engine == "Hybrid" && hybridPlaybackControls { return 0 }
        return cleanStyle''', '''        if engine == "Hybrid" {
            if hybridPlaybackControls { return 0 }
            // System style 0 shows the full overlay. Keep a minimal style
            // when the user has explicitly disabled full controls.
            return cleanStyle == 0 ? 1 : cleanStyle
        }
        return cleanStyle''')
change('Toggle("Show pause / resume controls",', 'Toggle("Full system playback controls (optional)",')
change('Text("On: use native PiP play/pause, with the Hybrid ring and colors. Tap the floating window to reveal controls. Off: restore the previous minimal control style. Close the floating window before changing this setting. Native controls may also include close and resize.")',
       'Text("Off (default): request minimal PiP controls. On: native play/pause, but iPadOS may cover the digits with video controls. Custom corner buttons are not supported by the current PiP renderer. Close PiP before changing this setting.")')
change('''                    if model.engine == "Clean" || (model.engine == "Hybrid" && !model.hybridPlaybackControls) {
                        Picker("Control style", selection: Binding(get: { model.cleanStyle }, set: { model.changeCleanStyle($0) })) {
                            Text("System (0)").tag(0)''', '''                    if model.engine == "Clean" || (model.engine == "Hybrid" && !model.hybridPlaybackControls) {
                        Picker("Control style", selection: Binding(get: { model.engine == "Hybrid" ? model.effectiveMediaControlStyle : model.cleanStyle }, set: { model.changeCleanStyle($0) })) {
                            if model.engine == "Clean" { Text("System (0)").tag(0) }''')

# Keep the V0.5.5 main and compact UI intact; do not apply V0.5.6.
change('Text("Silent • V0.5.5")', 'Text("Silent • V0.5.7")')
for a, b in [("MARKETING_VERSION: '0.5.5'", "MARKETING_VERSION: '0.5.7'"),
             ("CURRENT_PROJECT_VERSION: '10'", "CURRENT_PROJECT_VERSION: '12'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: ' + a)
    t = t.replace(a, b, 1)
source.write_text(s)
project.write_text(t)
print('Applied V0.5.7 layout restoration; Hybrid minimal controls')
