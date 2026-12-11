from pathlib import Path
p=Path('Sources/TalkTimer.swift')
s=p.read_text()
if 'Silent • V0.4' in s: raise SystemExit('Already upgraded')
def change(a,b):
 global s
 if s.count(a)!=1: raise SystemExit('Unexpected V0.3 baseline: '+a[:100])
 s=s.replace(a,b,1)
change('    private var activeCompact = false', '''    private var activeCompact = false
    @Published var engine = "Standard"
    @Published var experimentalOpacity = 1.0
    @Published var experimentalRing = true
    weak var callSourceView: UIView?
    private var callController: AVPictureInPictureVideoCallViewController?
    private var callFace: ExperimentalTimerFace?
    private var configuredEngine = "Standard"
    private var opening = false
    func selectEngine(_ value: String) {
        guard !floatingActive, !opening else { return }
        engine = value
        observation?.invalidate(); observation = nil
        pip?.delegate = nil; pip = nil
        callController = nil; callFace = nil
        possible = false
        prepare()
    }''')
change('''        let source = AVPictureInPictureController.ContentSource(sampleBufferDisplayLayer: layer, playbackDelegate: self)
        let p = AVPictureInPictureController(contentSource: source)''','''        let source: AVPictureInPictureController.ContentSource
        if engine == "Advanced" {
            guard let anchor = callSourceView, anchor.window != nil else {
                status = "Advanced: source view not ready; return to timer"; return
            }
            let vc = AVPictureInPictureVideoCallViewController()
            vc.preferredContentSize = compactPiP ? CGSize(width: 640, height: 216) : CGSize(width: 320, height: 240)
            vc.view.backgroundColor = .clear
            vc.view.isOpaque = false
            let face = ExperimentalTimerFace(model: self)
            face.translatesAutoresizingMaskIntoConstraints = false
            vc.view.addSubview(face)
            NSLayoutConstraint.activate([face.leadingAnchor.constraint(equalTo: vc.view.leadingAnchor), face.trailingAnchor.constraint(equalTo: vc.view.trailingAnchor), face.topAnchor.constraint(equalTo: vc.view.topAnchor), face.bottomAnchor.constraint(equalTo: vc.view.bottomAnchor)])
            callController = vc; callFace = face
            source = AVPictureInPictureController.ContentSource(activeVideoCallSourceView: anchor, contentViewController: vc)
        } else {
            source = AVPictureInPictureController.ContentSource(sampleBufferDisplayLayer: layer, playbackDelegate: self)
        }
        let p = AVPictureInPictureController(contentSource: source)
        configuredEngine = engine
        if engine == "Clean" && p.responds(to: NSSelectorFromString("setControlsStyle:")) {
            p.setValue(NSNumber(value: 2), forKey: "controlsStyle")
        }''')
change('''            DispatchQueue.main.async { self?.possible = controller.isPictureInPicturePossible; self?.status = controller.isPictureInPicturePossible ? "Floating window ready" : "Waiting for Picture-in-Picture…" }''','''            DispatchQueue.main.async { [weak self, weak controller] in
                guard let self = self, let controller = controller, self.pip === controller else { return }
                self.possible = controller.isPictureInPicturePossible
                if !self.floatingActive && !self.opening { self.status = self.possible ? "Floating window ready • " + self.configuredEngine : "Waiting for Picture-in-Picture…" }
            }''')
change('''        guard possible, !floatingActive else { return }
        activeCompact = compactPiP''','''        guard possible, !floatingActive, !opening else { return }
        opening = true
        status = "Opening " + configuredEngine + " window…"
        if configuredEngine == "Advanced" {
            callController?.preferredContentSize = compactPiP ? CGSize(width: 640, height: 216) : CGSize(width: 320, height: 240)
            callFace?.setNeedsDisplay()
        }
        activeCompact = compactPiP''')
change('''{ floatingActive = true }''','''{ opening = false; floatingActive = true; status = "Floating timer active • " + configuredEngine }''')
change('''{ floatingActive = false; layer.flush(); renderFrame() }''','''{ opening = false; floatingActive = false; status = "Floating window ready • " + configuredEngine; layer.flush(); renderFrame() }''')
change('''{ floatingActive = false; status = error.localizedDescription }''','''{ opening = false; floatingActive = false; status = "PiP failed: " + error.localizedDescription + " — try Standard" }''')
change('''        renderFrame()
    }
    private func renderFrame()''','''        renderFrame()
        callFace?.setNeedsDisplay()
    }
    private func renderFrame()''')
change('''    let model: TimerModel
    func makeUIView(context: Context) -> PreviewView''','''    let model: TimerModel
    func makeUIView(context: Context) -> PreviewView''')
change('''v.layer.addSublayer(model.layer); return v''','''v.layer.addSublayer(model.layer); model.callSourceView = v; return v''')
change('''        if model.layer.superlayer !== uiView.layer''','''        model.callSourceView = uiView
        if model.layer.superlayer !== uiView.layer''')
change('Circle().stroke(Color.gray.opacity(0.25), lineWidth: 7)','Circle().strokeBorder(Color.gray.opacity(0.25), lineWidth: 7)')
change('''                        .rotationEffect(.degrees(-90))''','''                        .padding(4).rotationEffect(.degrees(-90))''')
change('Text("Silent • V0.3")','Text("Silent • V0.4")')
change('''                Section("Display") {''','''                Section("Floating engine — experimental") {
                    Picker("Engine", selection: Binding(get: { model.engine }, set: { model.selectEngine($0) })) {
                        Text("Standard").tag("Standard")
                        Text("Clean").tag("Clean")
                        Text("Advanced").tag("Advanced")
                    }.disabled(model.floatingActive)
                    Text("Standard retains playback controls. Clean tries an undocumented control style. Advanced uses video-call PiP; custom buttons cannot receive touches. Restart the app to return to Standard.").font(.caption).foregroundStyle(.secondary)
                    if model.engine == "Advanced" {
                        Toggle("Floating progress ring", isOn: $model.experimentalRing)
                        Text("Requested background opacity: \\(Int(model.experimentalOpacity * 100))%")
                        Slider(value: $model.experimentalOpacity, in: 0...1)
                        Text("System compositing may remain opaque. Close and reopen PiP to change its preferred size.").font(.caption).foregroundStyle(.secondary)
                    }
                }
                Section("Display") {''')
s += '''
// Independent UIView renderer for the experimental video-call content source.
final class ExperimentalTimerFace: UIView {
    weak var model: TimerModel?
    init(model: TimerModel) {
        self.model = model
        super.init(frame: .zero)
        isOpaque = false; backgroundColor = .clear; contentMode = .redraw
    }
    required init?(coder: NSCoder) { return nil }
    override func draw(_ rect: CGRect) {
        guard let m = model, let c = UIGraphicsGetCurrentContext() else { return }
        let w = bounds.width, h = bounds.height
        guard w > 0, h > 0 else { return }
        c.clear(bounds)
        c.setFillColor(m.backgroundColor.withAlphaComponent(CGFloat(m.experimentalOpacity)).cgColor)
        c.fill(bounds)
        let ring = m.experimentalRing && !m.digitsOnly && (m.countdown || !m.unlimited) && h >= w * 0.55
        let side = min(w,h), center = CGPoint(x:w/2,y:h/2)
        if ring {
            let radius = side * 0.43, stroke = max(2, side * 0.025)
            c.setLineWidth(stroke); c.setLineCap(.round)
            c.setStrokeColor(UIColor.gray.withAlphaComponent(0.4).cgColor)
            c.addEllipse(in: CGRect(x:center.x-radius,y:center.y-radius,width:radius*2,height:radius*2)); c.strokePath()
            if m.progress > 0 {
                c.setStrokeColor(m.tint.cgColor)
                c.addArc(center:center,radius:radius,startAngle: -.pi/2,endAngle: -.pi/2 + 2 * .pi * m.progress,clockwise:false); c.strokePath()
            }
        }
        func text(_ value:String, size:CGFloat, y:CGFloat, color:UIColor, weight:UIFont.Weight, maxWidth:CGFloat) {
            let font = UIFont.monospacedDigitSystemFont(ofSize:size,weight:weight)
            let measured = (value as NSString).size(withAttributes:[.font:font])
            let fitted = UIFont.monospacedDigitSystemFont(ofSize:size * min(1,maxWidth/max(1,measured.width)),weight:weight)
            let attrs:[NSAttributedString.Key:Any] = [.font:fitted,.foregroundColor:color]
            let actual = (value as NSString).size(withAttributes:attrs)
            (value as NSString).draw(at:CGPoint(x:(w-actual.width)/2,y:y-actual.height/2),withAttributes:attrs)
        }
        let label = !m.digitsOnly && h > 80
        text(m.display,size:side*(ring ? 0.22 : 0.48),y:h/2,color:m.tint,weight:.bold,maxWidth:ring ? side*0.75 : w*0.91)
        if label {
            text(m.countdown ? "REMAINING" : "ELAPSED",size:side*0.075,y:h*0.18,color:.lightGray,weight:.medium,maxWidth:w*0.85)
            if !m.running { text("PAUSED",size:side*0.075,y:h*0.82,color:.lightGray,weight:.medium,maxWidth:w*0.85) }
        }
    }
}
'''
p.write_text(s)
p=Path('project.yml'); t=p.read_text(); p.write_text(t.replace("MARKETING_VERSION: '0.3'", "MARKETING_VERSION: '0.4'").replace("CURRENT_PROJECT_VERSION: '3'", "CURRENT_PROJECT_VERSION: '4'"))
