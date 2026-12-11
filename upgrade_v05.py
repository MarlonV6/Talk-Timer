from pathlib import Path
p=Path('Sources/TalkTimer.swift'); s=p.read_text()
def change(a,b):
    global s
    if s.count(a)!=1: raise SystemExit('Unexpected V0.4 baseline: '+a[:120])
    s=s.replace(a,b,1)
change('    private var opening = false', '''    private var opening = false
    @Published var cleanStyle = 1
    @Published var retryOnce = false
    @Published var diagnosticEvents: [String] = []
    @Published var advancedAspect = "4:3"
    @Published var advancedDigitScale = 1.0
    @Published var advancedRingScale = 1.0
    @Published var advancedBackground = "Match timer"
    private var retryGeneration = 0
    private var lastFaceSize = CGSize.zero
    var advancedSize: CGSize {
        if compactPiP { return CGSize(width: 640, height: 216) }
        switch advancedAspect {
        case "1:1": return CGSize(width: 320, height: 320)
        case "16:9": return CGSize(width: 640, height: 360)
        case "3:1": return CGSize(width: 640, height: 216)
        default: return CGSize(width: 320, height: 240)
        }
    }
    var advancedColor: UIColor {
        switch advancedBackground {
        case "Black": return .black
        case "Gray": return UIColor(white: 0.24, alpha: 1)
        case "Navy": return UIColor(red: 0.06, green: 0.09, blue: 0.14, alpha: 1)
        default: return backgroundColor
        }
    }
    func logPiP(_ event: String) {
        let state = UIApplication.shared.applicationState
        let stateName = state == .active ? "active" : state == .background ? "background" : "inactive"
        let stamp = ISO8601DateFormatter().string(from: Date())
        diagnosticEvents.append("\\(stamp) • \\(configuredEngine) • \\(stateName) • \\(display) • \\(event)")
        if diagnosticEvents.count > 80 { diagnosticEvents.removeFirst(diagnosticEvents.count - 80) }
    }
    func recordFaceSize(_ size: CGSize) {
        guard size != lastFaceSize else { return }
        lastFaceSize = size
        logPiP("Advanced content size \\(Int(size.width)) × \\(Int(size.height)) pt")
    }
    func changeCleanStyle(_ style: Int) {
        guard !floatingActive, !opening else { return }
        cleanStyle = style
        if engine == "Clean" { selectEngine("Clean") }
    }
    func recoverIfArmed(_ controller: AVPictureInPictureController) {
        guard configuredEngine != "Standard", retryOnce else { return }
        retryOnce = false
        let generation = retryGeneration
        // One attempt only; never force a background app to reopen PiP.
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { [weak self, weak controller] in
            guard let self = self, let controller = controller, self.pip === controller,
                  self.retryGeneration == generation else { return }
            guard UIApplication.shared.applicationState == .active, self.running,
                  !self.floatingActive, !self.opening, controller.isPictureInPicturePossible else {
                self.logPiP("Retry unavailable; reopen manually without resetting timer")
                return
            }
            self.logPiP("One-shot foreground retry")
            self.possible = true
            self.float()
        }
    }''')
change('        engine = value\n        observation?', '        retryGeneration += 1\n        retryOnce = false\n        engine = value\n        observation?')
# Both identical size expressions intentionally replaced with checked count.
a='compactPiP ? CGSize(width: 640, height: 216) : CGSize(width: 320, height: 240)'
if s.count(a)!=2: raise SystemExit('Advanced size anchors missing')
s=s.replace(a,'advancedSize')
change('if engine == "Clean" && p.responds(to: NSSelectorFromString("setControlsStyle:")) {\n            p.setValue(NSNumber(value: 2), forKey: "controlsStyle")\n        }','''if engine == "Clean" && cleanStyle != 0 && p.responds(to: NSSelectorFromString("setControlsStyle:")) {
            p.setValue(NSNumber(value: cleanStyle), forKey: "controlsStyle")
        }''')
change('        opening = true\n        status = "Opening ', '        retryGeneration += 1\n        opening = true\n        logPiP("Start requested")\n        status = "Opening ')
change('{ opening = false; floatingActive = true; status = "Floating timer active • " + configuredEngine }','''{
        guard pip === controller else { return }
        floatingActive = true
        logPiP("Will start")
    }
    func pictureInPictureControllerDidStartPictureInPicture(_ controller: AVPictureInPictureController) {
        guard pip === controller else { return }
        opening = false; floatingActive = true
        status = "Floating timer active • " + configuredEngine
        logPiP("Did start")
    }
    func pictureInPictureControllerWillStopPictureInPicture(_ controller: AVPictureInPictureController) {
        guard pip === controller else { return }
        logPiP("Will stop")
    }''')
change('{ opening = false; floatingActive = false; status = "Floating window ready • " + configuredEngine; layer.flush(); renderFrame() }','''{
        guard pip === controller else { return }
        opening = false; floatingActive = false
        status = "Floating window closed • " + configuredEngine + (running ? " • timer running" : "")
        logPiP("Did stop; timer unchanged")
        layer.flush(); renderFrame()
        recoverIfArmed(controller)
    }''')
change('{ opening = false; floatingActive = false; status = "PiP failed: " + error.localizedDescription + " — try Standard" }','''{ opening = false; floatingActive = false; retryOnce = false; status = "PiP failed: " + error.localizedDescription + " — try Standard"; logPiP("Start failed: " + error.localizedDescription) }''')
change('                    if model.engine == "Advanced" {\n                        Toggle("Floating progress ring"', '''                    if model.engine == "Clean" {
                        Picker("Control style", selection: Binding(get: { model.cleanStyle }, set: { model.changeCleanStyle($0) })) {
                            Text("System (0)").tag(0)
                            Text("Experimental (1)").tag(1)
                            Text("V0.4 style (2)").tag(2)
                        }.disabled(model.floatingActive)
                        Text("Styles 1 and 2 are undocumented. Test center taps before a talk.").font(.caption).foregroundStyle(.secondary)
                    }
                    if model.engine != "Standard" {
                        Toggle("Arm one foreground retry", isOn: $model.retryOnce)
                        Text("If PiP closes, try once only while this app is active and the timer runs. May reopen an intentionally closed window; off by default. Background recovery is not guaranteed.").font(.caption).foregroundStyle(.secondary)
                    }
                    if model.engine == "Advanced" {
                        Picker("Preferred proportions", selection: $model.advancedAspect) {
                            ForEach(["4:3", "16:9", "1:1", "3:1"], id: \\.self) { Text($0).tag($0) }
                        }.disabled(model.floatingActive || model.compactPiP)
                        Text("Digit scale: \\(Int(model.advancedDigitScale * 100))%")
                        Slider(value: $model.advancedDigitScale, in: 0.65...1.35, step: 0.05)
                        Text("Ring thickness: \\(Int(model.advancedRingScale * 100))%")
                        Slider(value: $model.advancedRingScale, in: 0.5...2.0, step: 0.1)
                        Picker("Floating background", selection: $model.advancedBackground) {
                            ForEach(["Match timer", "Black", "Navy", "Gray"], id: \\.self) { Text($0).tag($0) }
                        }
                        Toggle("Floating progress ring"''')
change('                Section("Display") {','''                Section("PiP diagnostics") {
                    Text("Local session log; includes lifecycle, app state, timer value and Advanced content dimensions, not screen position.").font(.caption).foregroundStyle(.secondary)
                    Button("Copy diagnostic log") { UIPasteboard.general.string = model.diagnosticEvents.joined(separator: "\\n") }
                    Button("Clear log") { model.diagnosticEvents.removeAll() }
                    Text(model.diagnosticEvents.suffix(5).joined(separator: "\\n")).font(.caption2).textSelection(.enabled)
                }
                Section("Display") {''')
change('    override func draw(_ rect: CGRect) {\n        guard let m = model', '''    override func layoutSubviews() {
        super.layoutSubviews()
        let size = bounds.size
        DispatchQueue.main.async { [weak self] in self?.model?.recordFaceSize(size) }
    }
    override func draw(_ rect: CGRect) {
        guard let m = model''')
change('m.backgroundColor.withAlphaComponent','m.advancedColor.withAlphaComponent')
change('stroke = max(2, side * 0.025)','stroke = max(1, side * 0.025 * CGFloat(m.advancedRingScale))')
change('size:side*(ring ? 0.22 : 0.48)','size:side*(ring ? 0.22 : 0.48)*CGFloat(m.advancedDigitScale)')
change('Text("Silent • V0.4")','Text("Silent • V0.5")')
change('System compositing may remain opaque. Close and reopen PiP to change its preferred size.','V0.4 testing showed no true transparency. This still requests content alpha only. Close and reopen PiP to change preferred size.')
p.write_text(s)
p=Path('project.yml'); t=p.read_text(); p.write_text(t.replace("MARKETING_VERSION: '0.4'", "MARKETING_VERSION: '0.5'").replace("CURRENT_PROJECT_VERSION: '4'", "CURRENT_PROJECT_VERSION: '5'"))
