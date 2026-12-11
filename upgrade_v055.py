from pathlib import Path
p = Path('Sources/TalkTimer.swift')
s = p.read_text()
def change(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.5.4 baseline: ' + a[:120])
    s = s.replace(a, b, 1)
change('    @Published var cleanStyle = 1', '''    @Published var cleanStyle = 1
    @Published private(set) var hybridPlaybackControls = UserDefaults.standard.object(forKey: "hybridPlaybackControls") as? Bool ?? true
    var canChangeHybridControls: Bool { !floatingActive && !opening }
    var effectiveMediaControlStyle: Int {
        if engine == "Hybrid" && hybridPlaybackControls { return 0 }
        return cleanStyle
    }
    func changeHybridPlaybackControls(_ enabled: Bool) {
        guard engine == "Hybrid", canChangeHybridControls, enabled != hybridPlaybackControls else { return }
        hybridPlaybackControls = enabled
        UserDefaults.standard.set(enabled, forKey: "hybridPlaybackControls")
        selectEngine("Hybrid")
    }''')
change('''if (engine == "Clean" || engine == "Hybrid") && cleanStyle != 0 && p.responds(to: NSSelectorFromString("setControlsStyle:")) {
            p.setValue(NSNumber(value: cleanStyle), forKey: "controlsStyle")''','''if (engine == "Clean" || engine == "Hybrid") && effectiveMediaControlStyle != 0 && p.responds(to: NSSelectorFromString("setControlsStyle:")) {
            p.setValue(NSNumber(value: effectiveMediaControlStyle), forKey: "controlsStyle")''')
change('logPiP("Hybrid requested style \\(cleanStyle); frame', 'logPiP("Hybrid requested style \\(effectiveMediaControlStyle); playback controls \\(hybridPlaybackControls ? "on" : "off"); frame')
change('''    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, setPlaying playing: Bool) { DispatchQueue.main.async { self.setRunning(playing) } }''','''    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, setPlaying playing: Bool) {
        DispatchQueue.main.async { [weak self, weak pictureInPictureController] in
            guard let self = self, let controller = pictureInPictureController, self.pip === controller else { return }
            let changed = self.running != playing
            self.setRunning(playing)
            if self.configuredEngine == "Hybrid" {
                self.logPiP("Hybrid playback command: " + (playing ? "resume" : "pause") + (changed ? " applied" : " already in requested state"))
                controller.invalidatePlaybackState()
            }
        }
    }''')
change('''                    if model.engine == "Clean" || model.engine == "Hybrid" {
                        Picker("Control style",''','''                    if model.engine == "Hybrid" {
                        Toggle("Show pause / resume controls", isOn: Binding(get: { model.hybridPlaybackControls }, set: { model.changeHybridPlaybackControls($0) }))
                            .disabled(!model.canChangeHybridControls)
                        Text("On: use native PiP play/pause, with the Hybrid ring and colors. Tap the floating window to reveal controls. Off: restore the previous minimal control style. Close the floating window before changing this setting. Native controls may also include close and resize.").font(.caption).foregroundStyle(.secondary)
                    }
                    if model.engine == "Clean" || (model.engine == "Hybrid" && !model.hybridPlaybackControls) {
                        Picker("Control style",''')
change('Text("Silent • V0.5.4")', 'Text("Silent • V0.5.5")')
project = Path('project.yml'); t = project.read_text()
for a,b in [("MARKETING_VERSION: '0.5.4'", "MARKETING_VERSION: '0.5.5'"), ("CURRENT_PROJECT_VERSION: '9'", "CURRENT_PROJECT_VERSION: '10'")]:
    if t.count(a) != 1: raise SystemExit('Unexpected project version: '+a)
    t = t.replace(a,b,1)
p.write_text(s); project.write_text(t)
print('Applied Talk Timer V0.5.5 Hybrid playback controls')
