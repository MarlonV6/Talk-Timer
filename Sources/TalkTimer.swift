import SwiftUI
import AVKit
import AVFoundation
import CoreMedia
import CoreVideo
import UIKit

struct TimerPalette {
    static let presets: [(String, String)] = [("Neon green", "39FF14"), ("Bright green", "00E676"), ("Mint", "65E5A5"), ("Cyan", "00E5FF"), ("Sky blue", "40A9FF"), ("Amber", "FFBF00"), ("Orange", "FF9100"), ("Red", "FF3434"), ("Purple", "BF80FF"), ("White", "FFFFFF")]
    static func color(_ hex: String) -> UIColor {
        let n = UInt32(hex, radix: 16) ?? 0x39FF14
        return UIColor(red: CGFloat((n >> 16) & 255)/255, green: CGFloat((n >> 8) & 255)/255, blue: CGFloat(n & 255)/255, alpha: 1)
    }
    static func hex(_ color: Color) -> String {
        var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
        guard UIColor(color).getRed(&r, green: &g, blue: &b, alpha: &a) else { return "39FF14" }
        func byte(_ v: CGFloat) -> Int { Int((min(1, max(0, v))*255).rounded()) }
        return String(format: "%02X%02X%02X", byte(r), byte(g), byte(b))
    }
    static func saved(_ key: String, _ fallback: String) -> String {
        let value = UserDefaults.standard.string(forKey: key) ?? fallback
        return value.count == 6 && UInt32(value, radix: 16) != nil ? value : fallback
    }
}

final class TimerModel: NSObject, ObservableObject, AVPictureInPictureSampleBufferPlaybackDelegate, AVPictureInPictureControllerDelegate {
    @Published var countdown = true { didSet { reset() } }
    @Published var target = 10 { didSet { reset() } }
    @Published var unlimited = false { didSet { reset() } }
    @Published var running = false
    @Published var elapsed = 0
    @Published var status = "Preparing floating window…"
    @Published var possible = false
    @Published var normalHex = TimerPalette.saved("normalHex", "39FF14") { didSet { saveAppearance() } }
    @Published var yellowHex = TimerPalette.saved("yellowHex", "FFFF00") { didSet { saveAppearance() } }
    @Published var orangeHex = TimerPalette.saved("orangeHex", "FF9500") { didSet { saveAppearance() } }
    @Published var redHex = TimerPalette.saved("redHex", "FF3030") { didSet { saveAppearance() } }
    @Published var digitsOnly = UserDefaults.standard.bool(forKey: "digitsOnly") { didSet { saveAppearance() } }
    @Published var backgroundShade = UserDefaults.standard.object(forKey: "backgroundShade") as? Double ?? 0.0 { didSet { saveAppearance() } }
    func saveAppearance() {
        let d = UserDefaults.standard
        d.set(normalHex, forKey: "normalHex"); d.set(yellowHex, forKey: "yellowHex")
        d.set(orangeHex, forKey: "orangeHex"); d.set(redHex, forKey: "redHex")
        d.set(digitsOnly, forKey: "digitsOnly"); d.set(backgroundShade, forKey: "backgroundShade")
        renderFrame()
    }
    func restoreAppearance() {
        normalHex = "39FF14"; yellowHex = "FFFF00"; orangeHex = "FF9500"; redHex = "FF3030"
        digitsOnly = false; backgroundShade = 0
    }
    let layer = AVSampleBufferDisplayLayer()
    private var pip: AVPictureInPictureController?
    private var observation: NSKeyValueObservation?
    private var ticker: Timer?
    private var start: TimeInterval?
    private var accumulated: TimeInterval = 0
    private var timebase: CMTimebase?
    var remaining: Int { target * 60 - elapsed }
    var display: String {
        let n = countdown ? remaining : elapsed
        let a = abs(n)
        return (n < 0 ? "+" : "") + String(format: "%02d:%02d", a / 60, a % 60)
    }
    var tint: UIColor {
        if !countdown && unlimited { return TimerPalette.color(normalHex) }
        if remaining <= 30 { return TimerPalette.color(redHex) }
        if remaining <= 60 { return TimerPalette.color(orangeHex) }
        if remaining <= 120 { return TimerPalette.color(yellowHex) }
        return TimerPalette.color(normalHex)
    }
    override init() {
        super.init()
        layer.videoGravity = .resizeAspect
        var tb: CMTimebase?
        CMTimebaseCreateWithSourceClock(allocator: kCFAllocatorDefault, sourceClock: CMClockGetHostTimeClock(), timebaseOut: &tb)
        if let tb = tb { timebase = tb; layer.controlTimebase = tb; CMTimebaseSetTime(tb, time: .zero); CMTimebaseSetRate(tb, rate: 1) }
        ticker = Timer.scheduledTimer(withTimeInterval: 0.25, repeats: true) { [weak self] _ in self?.tick() }
        if let ticker = ticker { RunLoop.main.add(ticker, forMode: .common) }
    }
    func prepare() {
        guard pip == nil else { return }
        guard AVPictureInPictureController.isPictureInPictureSupported() else { status = "Picture-in-Picture unavailable"; return }
        do { try AVAudioSession.sharedInstance().setCategory(.playback, mode: .moviePlayback); try AVAudioSession.sharedInstance().setActive(true) }
        catch { status = "Audio session: \(error.localizedDescription)" }
        let source = AVPictureInPictureController.ContentSource(sampleBufferDisplayLayer: layer, playbackDelegate: self)
        let p = AVPictureInPictureController(contentSource: source)
        p.delegate = self
        p.requiresLinearPlayback = true
        pip = p
        observation = p.observe(\.isPictureInPicturePossible, options: [.initial, .new]) { [weak self] controller, _ in
            DispatchQueue.main.async { self?.possible = controller.isPictureInPicturePossible; self?.status = controller.isPictureInPicturePossible ? "Floating window ready" : "Waiting for Picture-in-Picture…" }
        }
        tick()
    }
    func toggle() { setRunning(!running) }
    func setRunning(_ value: Bool) {
        guard value != running else { return }
        let now = ProcessInfo.processInfo.systemUptime
        if value { start = now } else { if let s = start { accumulated += now - s }; start = nil }
        running = value; tick(); pip?.invalidatePlaybackState()
    }
    func reset() { start = nil; accumulated = 0; running = false; elapsed = 0; tick(); pip?.invalidatePlaybackState() }
    func float() { guard possible else { return }; pip?.startPictureInPicture() }
    private func tick() {
        let n = Int(accumulated + (start.map { ProcessInfo.processInfo.systemUptime - $0 } ?? 0))
        if n != elapsed { elapsed = n }
        renderFrame()
    }
    private func renderFrame() {
        if layer.status == .failed { layer.flush() }
        guard layer.isReadyForMoreMediaData else { return }
        let width = 640, height = 360
        var pixel: CVPixelBuffer?
        let attrs: CFDictionary = [kCVPixelBufferCGImageCompatibilityKey: true, kCVPixelBufferCGBitmapContextCompatibilityKey: true, kCVPixelBufferIOSurfacePropertiesKey: [:] as [String: Any]] as CFDictionary
        guard CVPixelBufferCreate(kCFAllocatorDefault, width, height, kCVPixelFormatType_32BGRA, attrs, &pixel) == kCVReturnSuccess, let pixel = pixel else { return }
        CVPixelBufferLockBaseAddress(pixel, [])
        if let context = CGContext(data: CVPixelBufferGetBaseAddress(pixel), width: width, height: height, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(pixel), space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue) {
            let shade = CGFloat(min(1, max(0, backgroundShade)))
            context.setFillColor(UIColor(red: 0.06 + shade * 0.18, green: 0.09 + shade * 0.18, blue: 0.14 + shade * 0.18, alpha: 1).cgColor); context.fill(CGRect(x: 0, y: 0, width: width, height: height))
            context.translateBy(x: 0, y: CGFloat(height)); context.scaleBy(x: 1, y: -1)
            UIGraphicsPushContext(context)
            func draw(_ s: String, y: CGFloat, font: UIFont, color: UIColor) {
                let a: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: color]
                let size = (s as NSString).size(withAttributes: a)
                (s as NSString).draw(at: CGPoint(x: (CGFloat(width)-size.width)/2, y: y), withAttributes: a)
            }
            if digitsOnly {
                let font = UIFont.monospacedDigitSystemFont(ofSize: 150, weight: .bold)
                let size = (display as NSString).size(withAttributes: [.font: font])
                let fitted = UIFont.monospacedDigitSystemFont(ofSize: 150 * min(1, 600 / max(1, size.width)), weight: .bold)
                let h = (display as NSString).size(withAttributes: [.font: fitted]).height
                draw(display, y: (CGFloat(height)-h)/2, font: fitted, color: tint)
            } else {
                draw(countdown ? "REMAINING" : "ELAPSED", y: 30, font: .systemFont(ofSize: 28, weight: .semibold), color: .lightGray)
                let font = UIFont.monospacedDigitSystemFont(ofSize: 125, weight: .bold)
                let size = (display as NSString).size(withAttributes: [.font: font])
                draw(display, y: 90, font: .monospacedDigitSystemFont(ofSize: 125 * min(1, 600 / max(1, size.width)), weight: .bold), color: tint)
                draw(running ? (remaining < 0 && (countdown || !unlimited) ? "OVERTIME" : "") : "PAUSED", y: 278, font: .systemFont(ofSize: 28, weight: .medium), color: .lightGray)
            }
            UIGraphicsPopContext()
        }
        CVPixelBufferUnlockBaseAddress(pixel, [])
        var format: CMVideoFormatDescription?
        guard CMVideoFormatDescriptionCreateForImageBuffer(allocator: kCFAllocatorDefault, imageBuffer: pixel, formatDescriptionOut: &format) == noErr, let format = format else { return }
        var timing = CMSampleTimingInfo(duration: CMTime(value: 1, timescale: 4), presentationTimeStamp: timebase.map { CMTimebaseGetTime($0) } ?? .zero, decodeTimeStamp: .invalid)
        var sample: CMSampleBuffer?
        if CMSampleBufferCreateReadyWithImageBuffer(allocator: kCFAllocatorDefault, imageBuffer: pixel, formatDescription: format, sampleTiming: &timing, sampleBufferOut: &sample) == noErr, let sample = sample { layer.enqueue(sample) }
    }
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, setPlaying playing: Bool) { DispatchQueue.main.async { self.setRunning(playing) } }
    func pictureInPictureControllerTimeRangeForPlayback(_ pictureInPictureController: AVPictureInPictureController) -> CMTimeRange { CMTimeRange(start: .negativeInfinity, duration: .positiveInfinity) }
    func pictureInPictureControllerIsPlaybackPaused(_ pictureInPictureController: AVPictureInPictureController) -> Bool { !running }
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, didTransitionToRenderSize newRenderSize: CMVideoDimensions) {}
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, skipByInterval skipInterval: CMTime, completion: @escaping () -> Void) { completion() }
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, failedToStartPictureInPictureWithError error: Error) { status = error.localizedDescription }
}
final class PreviewView: UIView {
    var videoLayer: AVSampleBufferDisplayLayer?
    override func layoutSubviews() { super.layoutSubviews(); videoLayer?.frame = bounds }
}
struct VideoPreview: UIViewRepresentable {
    let model: TimerModel
    func makeUIView(context: Context) -> PreviewView { let v = PreviewView(); v.videoLayer = model.layer; v.layer.addSublayer(model.layer); return v }
    func updateUIView(_ uiView: PreviewView, context: Context) {
        if model.layer.superlayer !== uiView.layer { uiView.layer.addSublayer(model.layer) }
        model.layer.frame = uiView.bounds
    }
}
@main struct TalkTimerApp: App {
    @StateObject private var model = TimerModel()
    var body: some Scene { WindowGroup { ContentView(model: model) } }
}
struct ContentView: View {
    @ObservedObject var model: TimerModel
    @State private var showingSettings = false
    var body: some View {
        GeometryReader { geometry in
            let wide = geometry.size.width > geometry.size.height && geometry.size.width > 700
            ScrollView {
                VStack(spacing: wide ? 12 : 24) {
                    HStack {
                        Spacer()
                        Text("Talk Timer").font(.largeTitle.bold())
                        Spacer()
                    }.overlay(alignment: .trailing) {
                        Button { showingSettings = true } label: { Image(systemName: "gearshape").font(.title2) }.accessibilityLabel("Appearance settings")
                    }
                    Picker("Mode", selection: $model.countdown) { Text("Countdown").tag(true); Text("Count up").tag(false) }.pickerStyle(.segmented).disabled(model.running)
                    if wide {
                        HStack(alignment: .center, spacing: 28) {
                            timerPreview
                            controls.frame(maxWidth: 380)
                        }
                    } else {
                        timerPreview
                        controls
                    }
                    Text(model.status).font(.footnote).foregroundStyle(.secondary)
                    Text("Silent • V0.2").font(.footnote).foregroundStyle(.secondary)
                }.padding(wide ? 18 : 28).frame(maxWidth: wide ? 1050 : 600).frame(maxWidth: .infinity)
            }
        }.preferredColorScheme(.dark).onAppear { model.prepare() }
        .sheet(isPresented: $showingSettings) { AppearanceSettings(model: model).preferredColorScheme(.dark) }
    }
    private var timerPreview: some View {
        VideoPreview(model: model).aspectRatio(16/9, contentMode: .fit).clipShape(RoundedRectangle(cornerRadius: 20))
    }
    private var controls: some View {
        VStack(spacing: 16) {
            if !model.countdown { Toggle("Unlimited stopwatch", isOn: $model.unlimited).disabled(model.running) }
            if model.countdown || !model.unlimited {
                LazyVGrid(columns: Array(repeating: GridItem(.flexible()), count: 3), spacing: 12) {
                    ForEach([3,5,10,15,30,45], id: \.self) { m in Button("\(m) min") { model.target = m }.buttonStyle(.borderedProminent).tint(model.target == m ? .green : .gray) }
                }.disabled(model.running)
                Stepper("Target: \(model.target) minutes", value: $model.target, in: 1...180).disabled(model.running)
            }
            HStack(spacing: 24) {
                Button { model.reset() } label: { Label("Reset", systemImage: "arrow.counterclockwise") }.buttonStyle(.bordered)
                Button { model.toggle() } label: { Label(model.running ? "Pause" : "Start", systemImage: model.running ? "pause.fill" : "play.fill") }.buttonStyle(.borderedProminent).tint(.green)
            }.font(.title2)
            Button { model.float() } label: { Label("Open floating timer", systemImage: "pip.enter") }.buttonStyle(.borderedProminent).disabled(!model.possible).font(.title3)
        }
    }
}

struct AppearanceSettings: View {
    @ObservedObject var model: TimerModel
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        NavigationStack {
            Form {
                Section("Live appearance preview") {
                    VStack(spacing: 8) {
                        if !model.digitsOnly { Text(model.countdown ? "REMAINING" : "ELAPSED").font(.caption).foregroundStyle(.secondary) }
                        Text(model.display).font(.system(size: 62, weight: .bold, design: .monospaced)).minimumScaleFactor(0.4).lineLimit(1).foregroundStyle(Color(uiColor: model.tint))
                        if !model.digitsOnly { Text(model.running ? "RUNNING" : "PAUSED").font(.caption).foregroundStyle(.secondary) }
                    }.frame(maxWidth: .infinity).padding(16).background(Color(red: 0.06 + model.backgroundShade*0.18, green: 0.09 + model.backgroundShade*0.18, blue: 0.14 + model.backgroundShade*0.18), in: RoundedRectangle(cornerRadius: 14))
                    Text("Preview uses the current timer state; warning colors override the normal color near the target.").font(.caption).foregroundStyle(.secondary)
                }
                Section("Normal timer color") {
                    LazyVGrid(columns: Array(repeating: GridItem(.flexible()), count: 5), spacing: 14) {
                        ForEach(TimerPalette.presets.indices, id: \.self) { i in
                            let preset = TimerPalette.presets[i]
                            Button { model.normalHex = preset.1 } label: {
                                VStack(spacing: 5) {
                                    Circle().fill(Color(uiColor: TimerPalette.color(preset.1))).frame(width: 34, height: 34).overlay { if model.normalHex == preset.1 { Image(systemName: "checkmark").font(.headline).foregroundStyle(.black) } }
                                    Text(preset.0).font(.caption2).foregroundStyle(.primary)
                                }
                            }.buttonStyle(.plain).accessibilityLabel(preset.0)
                        }
                    }.padding(.vertical, 8)
                    HexColorRow(label: "Custom color", hex: $model.normalHex)
                }
                Section("Warning colors") {
                    HexColorRow(label: "2 minutes", hex: $model.yellowHex)
                    HexColorRow(label: "1 minute", hex: $model.orangeHex)
                    HexColorRow(label: "30 seconds / overtime", hex: $model.redHex)
                    Text("Unlimited stopwatch uses the normal color throughout.").font(.caption).foregroundStyle(.secondary)
                }
                Section("Display") {
                    Toggle("Digits only", isOn: $model.digitsOnly)
                    Slider(value: $model.backgroundShade, in: 0...1) { Text("Background brightness") } minimumValueLabel: { Image(systemName: "moon.fill") } maximumValueLabel: { Image(systemName: "sun.max.fill") }
                    Text("Background brightness only. iPadOS Picture-in-Picture does not provide a supported window opacity control.").font(.caption).foregroundStyle(.secondary)
                }
                Section { Button("Restore appearance defaults", role: .destructive) { model.restoreAppearance() } }
            }.navigationTitle("Appearance").toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
        }
    }
}

struct HexColorRow: View {
    let label: String
    @Binding var hex: String
    @State private var draft = ""
    private var cleaned: String { draft.trimmingCharacters(in: .whitespacesAndNewlines).replacingOccurrences(of: "#", with: "").uppercased() }
    private var valid: Bool { cleaned.count == 6 && cleaned.allSatisfy { "0123456789ABCDEF".contains($0) } }
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            ColorPicker(label, selection: Binding(get: { Color(uiColor: TimerPalette.color(hex)) }, set: { hex = TimerPalette.hex($0) }), supportsOpacity: false)
            HStack {
                Text("#").foregroundStyle(.secondary)
                TextField("RRGGBB", text: $draft).textInputAutocapitalization(.characters).autocorrectionDisabled().font(.system(.body, design: .monospaced)).onSubmit { if valid { hex = cleaned } }
                Button("Apply") { hex = cleaned }.buttonStyle(.borderless).disabled(!valid)
            }
        }.onAppear { draft = hex }.onChange(of: hex) { value in draft = value }
    }
}
