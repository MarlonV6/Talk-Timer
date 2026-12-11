import SwiftUI
import AVKit
import AVFoundation
import CoreMedia
import CoreVideo
import UIKit

final class TimerModel: NSObject, ObservableObject, AVPictureInPictureSampleBufferPlaybackDelegate, AVPictureInPictureControllerDelegate {
    @Published var countdown = true { didSet { reset() } }
    @Published var target = 10 { didSet { reset() } }
    @Published var unlimited = false { didSet { reset() } }
    @Published var running = false
    @Published var elapsed = 0
    @Published var status = "Preparing floating window…"
    @Published var possible = false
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
        if !countdown && unlimited { return UIColor(red: 0.4, green: 0.9, blue: 0.65, alpha: 1) }
        if remaining <= 30 { return .systemRed }
        if remaining <= 60 { return .systemOrange }
        if remaining <= 120 { return .systemYellow }
        return UIColor(red: 0.4, green: 0.9, blue: 0.65, alpha: 1)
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
            context.setFillColor(UIColor(red: 0.06, green: 0.09, blue: 0.14, alpha: 1).cgColor); context.fill(CGRect(x: 0, y: 0, width: width, height: height))
            context.translateBy(x: 0, y: CGFloat(height)); context.scaleBy(x: 1, y: -1)
            UIGraphicsPushContext(context)
            func draw(_ s: String, y: CGFloat, font: UIFont, color: UIColor) {
                let a: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: color]
                let size = (s as NSString).size(withAttributes: a)
                (s as NSString).draw(at: CGPoint(x: (CGFloat(width)-size.width)/2, y: y), withAttributes: a)
            }
            draw(countdown ? "REMAINING" : "ELAPSED", y: 30, font: .systemFont(ofSize: 28, weight: .semibold), color: .lightGray)
            draw(display, y: 90, font: .monospacedDigitSystemFont(ofSize: 125, weight: .bold), color: tint)
            draw(running ? (remaining < 0 && (countdown || !unlimited) ? "OVERTIME" : "") : "PAUSED", y: 278, font: .systemFont(ofSize: 28, weight: .medium), color: .lightGray)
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
    
    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, didTransitionToRenderSize newRenderSize: CMVideoDimensions) {}

    func pictureInPictureController(_ pictureInPictureController: AVPictureInPictureController, skipByInterval skipInterval: CMTime, completion: @escaping () -> Void) {
        completion()
    }
}

final class PreviewView: UIView {

final class PreviewView: UIView {
    var videoLayer: AVSampleBufferDisplayLayer?
    override func layoutSubviews() { super.layoutSubviews(); videoLayer?.frame = bounds }
}
struct VideoPreview: UIViewRepresentable {
    let model: TimerModel
    func makeUIView(context: Context) -> PreviewView { let v = PreviewView(); v.videoLayer = model.layer; v.layer.addSublayer(model.layer); return v }
    func updateUIView(_ uiView: PreviewView, context: Context) {}
}
@main struct TalkTimerApp: App {
    @StateObject private var model = TimerModel()
    var body: some Scene { WindowGroup { ContentView(model: model) } }
}
struct ContentView: View {
    @ObservedObject var model: TimerModel
    var body: some View {
        ScrollView { VStack(spacing: 24) {
            Text("Talk Timer").font(.largeTitle.bold())
            Picker("Mode", selection: $model.countdown) { Text("Countdown").tag(true); Text("Count up").tag(false) }.pickerStyle(.segmented).disabled(model.running)
            VideoPreview(model: model).aspectRatio(16/9, contentMode: .fit).clipShape(RoundedRectangle(cornerRadius: 20))
            if !model.countdown { Toggle("Unlimited stopwatch", isOn: $model.unlimited).disabled(model.running) }
            if model.countdown || !model.unlimited {
                LazyVGrid(columns: Array(repeating: GridItem(.flexible()), count: 3), spacing: 12) {
                    ForEach([3,5,10,15,30,45], id: \.self) { m in Button("\(m) min") { model.target = m }.buttonStyle(.borderedProminent).tint(model.target == m ? .green : .gray) }
                }.disabled(model.running)
                Stepper("Target: \(model.target) minutes", value: $model.target, in: 1...180).disabled(model.running)
            }
            HStack(spacing: 30) {
                Button { model.reset() } label: { Label("Reset", systemImage: "arrow.counterclockwise") }.buttonStyle(.bordered)
                Button { model.toggle() } label: { Label(model.running ? "Pause" : "Start", systemImage: model.running ? "pause.fill" : "play.fill") }.buttonStyle(.borderedProminent).tint(.green)
            }.font(.title2)
            Button { model.float() } label: { Label("Open floating timer", systemImage: "pip.enter") }.buttonStyle(.borderedProminent).disabled(!model.possible).font(.title3)
            Text(model.status).font(.footnote).foregroundStyle(.secondary)
            Text("Silent • V0.1 prototype").font(.footnote).foregroundStyle(.secondary)
        }.padding(28).frame(maxWidth: 600).frame(maxWidth: .infinity) }.preferredColorScheme(.dark).onAppear { model.prepare() }
    }
}
