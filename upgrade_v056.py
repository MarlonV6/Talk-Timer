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
       'UserDefaults.standard.object(forKey: "hybridPlaybackControlsV056") as? Bool ?? false')
change('UserDefaults.standard.set(enabled, forKey: "hybridPlaybackControls")',
       'UserDefaults.standard.set(enabled, forKey: "hybridPlaybackControlsV056")')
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
       'Text("Off (default): request minimal PiP controls. On: native play/pause, but iPadOS may cover the digits with video controls. For real corner buttons, use the native app window. Close PiP before changing this setting.")')
change('''                    if model.engine == "Clean" || (model.engine == "Hybrid" && !model.hybridPlaybackControls) {
                        Picker("Control style", selection: Binding(get: { model.cleanStyle }, set: { model.changeCleanStyle($0) })) {
                            Text("System (0)").tag(0)''', '''                    if model.engine == "Clean" || (model.engine == "Hybrid" && !model.hybridPlaybackControls) {
                        Picker("Control style", selection: Binding(get: { model.engine == "Hybrid" ? model.effectiveMediaControlStyle : model.cleanStyle }, set: { model.changeCleanStyle($0) })) {
                            if model.engine == "Clean" { Text("System (0)").tag(0) }''')

# The native window is a real SwiftUI view, not an image painted into PiP.
# Its buttons have independent hit targets outside the timer face.
change('    @State private var showingSettings = false', '''    @State private var showingSettings = false
    @State private var confirmingTimerReset = false
    @AppStorage("nativeCornerControls") private var nativeCornerControls = false''')
change('let compact = geometry.size.width < 480 || geometry.size.height < 420',
       'let compact = nativeCornerControls || geometry.size.width < 480 || geometry.size.height < 420')
change('''                    compactInterface
                        .padding(12)''', '''                    compactInterface(availableHeight: geometry.size.height)
                        .padding(8)''')
change('''    private var compactInterface: some View {
        VStack(spacing: 8) {
            HStack {
                Text("Talk Timer").font(.headline)
                Spacer()
                Button { showingSettings = true } label: { Image(systemName: "gearshape") }.accessibilityLabel("Appearance settings")
            }
            ZStack {
                VideoPreview(model: model)
                timerFace
            }.frame(height: 150).clipShape(RoundedRectangle(cornerRadius: 14))
            HStack {
                Button { model.reset() } label: { Image(systemName: "arrow.counterclockwise") }.accessibilityLabel("Reset").buttonStyle(.bordered)
                Button { model.toggle() } label: { Label(model.running ? "Pause" : (model.elapsed > 0 ? "Resume" : "Start"), systemImage: model.running ? "pause.fill" : "play.fill") }.buttonStyle(.borderedProminent).tint(.green)
                Button { model.float() } label: { Image(systemName: "pip.enter") }.accessibilityLabel("Open floating timer").buttonStyle(.bordered).disabled(!model.canOpenFloating || model.floatingActive)
            }
            DisclosureGroup("Timer setup") {
                Picker("Mode", selection: $model.countdown) { Text("Countdown").tag(true); Text("Count up").tag(false) }.pickerStyle(.segmented).disabled(model.running)
                controls
            }
        }
    }''', '''    private func cornerControl(_ symbol: String, label: String, tint: Color = .white, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 18, weight: .semibold))
                .foregroundStyle(tint)
                .frame(width: 44, height: 44)
                .background(Color.white.opacity(0.09), in: Circle())
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(label)
    }
    private func compactInterface(availableHeight: CGFloat) -> some View {
        let height = min(CGFloat(260), max(CGFloat(100), availableHeight - 62))
        return VStack(spacing: 5) {
            ZStack {
                Color(uiColor: model.backgroundColor)
                // Retain the actual source view for the existing PiP engines.
                VideoPreview(model: model).allowsHitTesting(false)
                // Cover the media preview so the native panel is independent
                // of the AVKit placeholder and its playback controls.
                Color(uiColor: model.backgroundColor)
                HStack(spacing: 4) {
                    VStack(spacing: 0) {
                        cornerControl("arrow.counterclockwise", label: "Reset timer") { requestTimerReset() }
                        Spacer(minLength: 4)
                        cornerControl(model.running ? "pause.fill" : "play.fill",
                                      label: model.running ? "Pause" : (model.elapsed > 0 ? "Resume" : "Start"),
                                      tint: Color(uiColor: model.tint)) { model.toggle() }
                    }
                    .frame(width: 44)
                    timerFace.padding(5).allowsHitTesting(false)
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                    VStack(spacing: 0) {
                        cornerControl("gearshape", label: "Appearance settings") { showingSettings = true }
                        Spacer(minLength: 4)
                        cornerControl(model.floatingActive ? "pip.exit" : "pip.enter",
                                      label: model.floatingActive ? "Close Picture-in-Picture" : "Open Picture-in-Picture") {
                            if model.floatingActive { model.closeFloatingIntentionally() }
                            else { model.float() }
                        }
                        .disabled(!model.floatingActive && !model.canOpenFloating)
                    }
                    .frame(width: 44)
                }.padding(6)
            }
            .frame(height: height)
            .clipShape(RoundedRectangle(cornerRadius: 14))
            DisclosureGroup("Timer setup") {
                Picker("Mode", selection: $model.countdown) { Text("Countdown").tag(true); Text("Count up").tag(false) }.pickerStyle(.segmented).disabled(model.running)
                controls
            }
            .font(.footnote)
            Text("Silent • V0.5.6 • Native window").font(.caption2).foregroundStyle(.secondary)
        }
        .frame(maxWidth: 480)
    }
    private func requestTimerReset() {
        confirmingTimerReset = true
    }''')
change('''        .sheet(isPresented: $showingSettings) { AppearanceSettings(model: model).preferredColorScheme(.dark) }''', '''        .sheet(isPresented: $showingSettings) { AppearanceSettings(model: model).preferredColorScheme(.dark) }
        .alert("Reset timer?", isPresented: $confirmingTimerReset) {
            Button("Cancel", role: .cancel) { }
            Button("Reset", role: .destructive) { model.resetFromControls() }
        } message: {
            Text("Return to the original time and leave the timer paused, ready to start again.")
        }''')
change('Button { model.reset() } label: { Label("Reset", systemImage: "arrow.counterclockwise") }',
       'Button { requestTimerReset() } label: { Label("Reset", systemImage: "arrow.counterclockwise") }')
change('''    func reset() { start = nil; accumulated = 0; running = false; elapsed = 0; tick(); pip?.invalidatePlaybackState() }''', '''    func reset() { start = nil; accumulated = 0; running = false; elapsed = 0; tick(); pip?.invalidatePlaybackState() }
    func resetFromControls() {
        retryOnce = false
        cancelHybridRetry()
        reset()
        logPiP("Timer reset by user; paused and ready")
    }
    func closeFloatingIntentionally() {
        retryOnce = false
        cancelHybridRetry()
        guard floatingActive else { return }
        pip?.stopPictureInPicture()
    }''')
change('''struct AppearanceSettings: View {
    @ObservedObject var model: TimerModel''', '''struct AppearanceSettings: View {
    @ObservedObject var model: TimerModel
    @AppStorage("nativeCornerControls") private var nativeCornerControls = false''')
change('''                Section("Display") {
                    Toggle("Digits only",''', '''                Section("Native window controls") {
                    Toggle("Compact corner layout", isOn: $nativeCornerControls).disabled(!model.canChangeHybridControls)
                    Text("Real corner buttons in the native app window. The layout also activates automatically in small windows. Use iPadOS Slide Over or windowed multitasking to keep this window above your notes. System PiP controls cannot be moved into these corners.").font(.caption).foregroundStyle(.secondary)
                }
                Section("Display") {
                    Toggle("Digits only",''')
change('Text("Silent • V0.5.5")', 'Text("Silent • V0.5.6")')

for a, b in [("MARKETING_VERSION: '0.5.5'", "MARKETING_VERSION: '0.5.6'"),
             ("CURRENT_PROJECT_VERSION: '10'", "CURRENT_PROJECT_VERSION: '11'")]:
    if t.count(a) != 1:
        raise SystemExit('Unexpected project version: ' + a)
    t = t.replace(a, b, 1)
source.write_text(s)
project.write_text(t)
print('Applied Talk Timer V0.5.6 clean Hybrid and native corner controls')
