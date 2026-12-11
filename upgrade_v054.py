from pathlib import Path
p = Path('Sources/TalkTimer.swift')
s = p.read_text()
def change(a,b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.5.3 baseline: '+a[:120])
    s = s.replace(a,b,1)
change('    @Published var retryOnce = false', '''    @Published var retryOnce = false
    @Published private(set) var hybridRetryPending = false
    func cancelHybridRetry() {
        guard hybridRetryPending else { return }
        retryGeneration += 1
        hybridRetryPending = false
        retryOnce = false
        logPiP("Hybrid retry cancelled; clock unchanged")
    }
    private func waitForHybridRetry(_ controller: AVPictureInPictureController, generation: Int, deadline: Date, stable: Int) {
        guard retryGeneration == generation, hybridRetryPending else { return }
        guard engine == "Hybrid", configuredEngine == "Hybrid", pip === controller,
              running, !opening, !floatingActive, !controller.isPictureInPictureActive,
              UIApplication.shared.applicationState == .active else {
            hybridRetryPending = false
            logPiP("Hybrid retry cancelled: app inactive, timer paused, or session changed")
            return
        }
        guard Date() < deadline else {
            hybridRetryPending = false
            logPiP("Hybrid retry readiness timed out; reopen manually")
            return
        }
        let ready = controller.isPictureInPicturePossible && !controller.isPictureInPictureSuspended
        if ready && stable >= 1 {
            hybridRetryPending = false
            possible = true
            logPiP("Hybrid one-shot retry; stable readiness confirmed")
            float()
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { [weak self, weak controller] in
            guard let self = self, self.retryGeneration == generation else { return }
            guard let controller = controller else { self.hybridRetryPending = false; return }
            self.waitForHybridRetry(controller, generation: generation, deadline: deadline, stable: ready ? stable + 1 : 0)
        }
    }''')
change('''        retryOnce = false
        let generation = retryGeneration
        // One attempt only; never force a background app to reopen PiP.''','''        retryOnce = false
        let generation = retryGeneration
        if configuredEngine == "Hybrid" {
            guard UIApplication.shared.applicationState == .active, running else {
                logPiP("Hybrid retry skipped: app inactive or timer paused; reopen manually")
                return
            }
            hybridRetryPending = true
            let deadline = Date().addingTimeInterval(4)
            logPiP("Hybrid one-shot armed retry waiting for readiness")
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { [weak self, weak controller] in
                guard let self = self, self.retryGeneration == generation else { return }
                guard let controller = controller else { self.hybridRetryPending = false; return }
                self.waitForHybridRetry(controller, generation: generation, deadline: deadline, stable: 0)
            }
            return
        }
        // One attempt only; never force a background app to reopen PiP.''')
change('''        retryGeneration += 1
        advancedPreparing = false
        advancedNeedsFreshSession = false
        retryOnce = false''','''        retryGeneration += 1
        hybridRetryPending = false
        advancedPreparing = false
        advancedNeedsFreshSession = false
        retryOnce = false''')
change('''        guard possible, !floatingActive, !opening else { return }
        retryGeneration += 1
        opening = true''','''        guard possible, !floatingActive, !opening else { return }
        hybridRetryPending = false
        retryGeneration += 1
        opening = true''')
change('''        if configuredEngine == "Hybrid" { activeHybridSize = hybridSize }''','''        if configuredEngine == "Hybrid" {
            activeHybridSize = hybridSize
            logPiP("Hybrid requested style \\(cleanStyle); frame \\(Int(activeHybridSize.width)) × \\(Int(activeHybridSize.height)) px")
        }''')
change('''        pip?.startPictureInPicture()
        if configuredEngine == "Advanced" {''','''        pip?.startPictureInPicture()
        if configuredEngine == "Hybrid" {
            let generation = retryGeneration
            DispatchQueue.main.asyncAfter(deadline: .now() + 8) { [weak self] in
                guard let self = self, self.retryGeneration == generation,
                      self.engine == "Hybrid", self.opening else { return }
                self.opening = false
                self.floatingActive = self.pip?.isPictureInPictureActive == true
                self.possible = self.pip?.isPictureInPicturePossible == true
                self.status = self.floatingActive ? "Floating timer active • Hybrid" : "Hybrid start timed out — reopen manually"
                self.logPiP(self.floatingActive ? "Hybrid watchdog: active session confirmed" : "Hybrid start watchdog timed out")
            }
        }
        if configuredEngine == "Advanced" {''')
change('''                        Text("If PiP closes, try once only while this app is active and the timer runs. May reopen an intentionally closed window; off by default. Background recovery is not guaranteed.").font(.caption).foregroundStyle(.secondary)''','''                        Text("If PiP closes, try once only while Talk Timer is active and the timer runs. May reopen an intentionally closed window; off by default. Does not bring Talk Timer to the foreground or launch another app.").font(.caption).foregroundStyle(.secondary)
                        if model.engine == "Hybrid" && model.hybridRetryPending {
                            Button("Cancel pending Hybrid retry") { model.cancelHybridRetry() }
                            Text("Waiting briefly for system readiness; timer continues.").font(.caption).foregroundStyle(.secondary)
                        }''')
change('Text("Silent • V0.5.3")','Text("Silent • V0.5.4")')
project=Path('project.yml'); t=project.read_text()
for a,b in [("MARKETING_VERSION: '0.5.3'", "MARKETING_VERSION: '0.5.4'"), ("CURRENT_PROJECT_VERSION: '8'", "CURRENT_PROJECT_VERSION: '9'")]:
    if t.count(a)!=1: raise SystemExit('Unexpected project version: '+a)
    t=t.replace(a,b,1)
p.write_text(s); project.write_text(t)
print('Applied Talk Timer V0.5.4 Hybrid reliability update')
