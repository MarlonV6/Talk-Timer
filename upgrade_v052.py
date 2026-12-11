from pathlib import Path
p = Path('Sources/TalkTimer.swift')
s = p.read_text()
def change(a,b):
    global s
    if s.count(a) != 1:
        raise SystemExit('Unexpected V0.5.1 baseline: '+a[:120])
    s = s.replace(a,b,1)

# Only Advanced uses this separately owned, freshly attached source view.
change('    @Published private var advancedPreparing = false', '''    @Published private var advancedPreparing = false
    private var advancedSourceFace: ExperimentalTimerFace?
    private var advancedReadinessSignature = ""
    var canResetAdvanced: Bool {
        engine == "Advanced" && !floatingActive && !opening && !advancedPreparing && pip?.isPictureInPictureActive != true
    }
    private func retireAdvancedSession() {
        observation?.invalidate(); observation = nil
        if let old = pip {
            old.canStartPictureInPictureAutomaticallyFromInline = false
            old.delegate = nil
            old.contentSource = nil
        }
        pip = nil
        callFace?.removeFromSuperview()
        callFace = nil; callController = nil
        advancedSourceFace?.removeFromSuperview()
        advancedSourceFace = nil
        possible = false
        advancedReadinessSignature = ""
        logPiP("Advanced content source, controller and source face released")
    }
    func resetAdvancedEngine() {
        guard canResetAdvanced else { return }
        retryGeneration += 1
        retryOnce = false
        advancedPreparing = false; opening = false
        retireAdvancedSession()
        advancedNeedsFreshSession = true
        status = "Advanced reset — close settings and tap Open floating timer"
        logPiP("Manual Advanced reset; clock unchanged")
    }
    private func freshAdvancedAnchor(in host: UIView) -> UIView {
        advancedSourceFace?.removeFromSuperview()
        let face = ExperimentalTimerFace(model: self)
        face.frame = host.bounds
        face.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        face.isUserInteractionEnabled = false
        host.addSubview(face)
        host.layoutIfNeeded()
        face.layoutIfNeeded()
        face.setNeedsDisplay()
        advancedSourceFace = face
        logPiP("Fresh source view attached: \\(Int(face.bounds.width)) × \\(Int(face.bounds.height)) pt")
        return face
    }''')
start = s.index('    private func openFreshAdvanced() {')
end = s.index('    private func advancedDidClose() {', start)
s = s[:start] + '''    private func openFreshAdvanced() {
        guard engine == "Advanced", !floatingActive, !opening, !advancedPreparing,
              pip?.isPictureInPictureActive != true else { return }
        guard UIApplication.shared.applicationState == .active else {
            status = "Return to Talk Timer to reopen Advanced"
            return
        }
        retryGeneration += 1
        let generation = retryGeneration
        advancedPreparing = true
        advancedNeedsFreshSession = true
        retireAdvancedSession()
        status = "Reconstructing Advanced session…"
        // Give AVKit time to finish tearing down the old content source.
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.25) { [weak self] in
            self?.waitForAdvanced(generation, attempts: 50, stable: 0)
        }
    }
    private func waitForAdvanced(_ generation: Int, attempts: Int, stable: Int) {
        guard retryGeneration == generation, engine == "Advanced", advancedPreparing else { return }
        guard UIApplication.shared.applicationState == .active else {
            advancedPreparing = false
            advancedNeedsFreshSession = true
            status = "Return to Talk Timer and tap Open again"
            logPiP("Reconstruction cancelled: app not active")
            return
        }
        let host = callSourceView
        let hostReady = host?.window?.windowScene?.activationState == .foregroundActive &&
            (host?.bounds.width ?? 0) > 1 && (host?.bounds.height ?? 0) > 1 &&
            host?.isHidden == false
        if hostReady && pip == nil { prepare() }
        let attached = advancedSourceFace?.window != nil && advancedSourceFace?.superview === host
        let controllerReady = pip?.isPictureInPicturePossible == true
        let signature = "host=\\(hostReady) source=\\(attached) possible=\\(controllerReady) suspended=\\(pip?.isPictureInPictureSuspended == true)"
        if signature != advancedReadinessSignature {
            advancedReadinessSignature = signature
            logPiP("Advanced readiness: " + signature)
        }
        let ready = hostReady && attached && controllerReady && pip?.isPictureInPictureSuspended != true
        if ready && stable >= 2 {
            advancedNeedsFreshSession = false
            advancedPreparing = false
            possible = true
            logPiP("Reconstructed Advanced session ready; stable readiness confirmed")
            float()
            return
        }
        guard attempts > 0 else {
            advancedPreparing = false
            advancedNeedsFreshSession = true
            status = "Advanced not ready — Reset Engine or tap Open to retry"
            logPiP("Reconstruction readiness timed out: " + signature)
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) { [weak self] in
            self?.waitForAdvanced(generation, attempts: attempts - 1, stable: ready ? stable + 1 : 0)
        }
    }
''' + s[end:]
change('''        retryGeneration += 1
        advancedPreparing = false
        advancedNeedsFreshSession = false
        retryOnce = false
        engine = value''','''        retryGeneration += 1
        advancedPreparing = false
        advancedNeedsFreshSession = false
        retryOnce = false
        if configuredEngine == "Advanced" { retireAdvancedSession() }
        engine = value''')
change('''            guard let anchor = callSourceView, anchor.window != nil else {
                status = "Advanced: source view not ready; return to timer"; return
            }
            let vc = AVPictureInPictureVideoCallViewController()''','''            guard let host = callSourceView, host.window != nil else {
                status = "Advanced: source view not ready; return to timer"; return
            }
            // Preserve the proven first-launch path; reconstruct the source on recovery.
            let anchor = advancedPreparing ? freshAdvancedAnchor(in: host) : host
            let vc = AVPictureInPictureVideoCallViewController()''')
change('''        callFace?.setNeedsDisplay()
    }
    private func renderFrame()''','''        callFace?.setNeedsDisplay()
        advancedSourceFace?.setNeedsDisplay()
    }
    private func renderFrame()''')
change('''        pip?.startPictureInPicture()
        if configuredEngine == "Advanced" {''','''        if configuredEngine == "Advanced" {
            guard UIApplication.shared.applicationState == .active,
                  pip?.isPictureInPicturePossible == true,
                  pip?.contentSource?.activeVideoCallSourceView?.window != nil else {
                opening = false
                advancedNeedsFreshSession = true
                status = "Advanced source not ready — tap Open again"
                logPiP("Start cancelled: source detached or app inactive")
                return
            }
            logPiP("Submitting Advanced start; source attached, app active")
        }
        pip?.startPictureInPicture()
        if configuredEngine == "Advanced" {''')
change('''                    self.status = "Advanced start timed out — tap Open to retry"
                    self.logPiP("Start watchdog timed out")''','''                    self.status = "Advanced start timed out — Reset Engine or tap Open"
                    self.logPiP("Start watchdog timed out; possible=\\(self.pip?.isPictureInPicturePossible == true) suspended=\\(self.pip?.isPictureInPictureSuspended == true)")''')
change('''            DispatchQueue.main.asyncAfter(deadline: .now() + 6) { [weak self] in''','''            DispatchQueue.main.asyncAfter(deadline: .now() + 8) { [weak self] in''')
change('''                        Text("If Advanced closes, return to Talk Timer and tap Open floating timer. A fresh session is prepared without resetting the clock. iPadOS still controls tap dismissal.").font(.caption).foregroundStyle(.secondary)''','''                        Text("After Advanced closes, return to Talk Timer and tap Open floating timer. Stay in Talk Timer until it opens or reports a timeout. Recovery rebuilds the content source without resetting the clock. iPadOS still controls tap dismissal.").font(.caption).foregroundStyle(.secondary)
                        Button("Reset Advanced Engine") { model.resetAdvancedEngine() }.disabled(!model.canResetAdvanced)
                        Text("Reset releases the floating session only; close settings before reopening.").font(.caption).foregroundStyle(.secondary)''')
change('Text("Silent • V0.5.1")','Text("Silent • V0.5.2")')
project = Path('project.yml')
t = project.read_text()
for a,b in [("MARKETING_VERSION: '0.5.1'", "MARKETING_VERSION: '0.5.2'"), ("CURRENT_PROJECT_VERSION: '6'", "CURRENT_PROJECT_VERSION: '7'")]:
    if t.count(a) != 1: raise SystemExit('Unexpected project version: '+a)
    t = t.replace(a,b,1)
p.write_text(s)
project.write_text(t)
print('Applied Talk Timer V0.5.2 Advanced session reconstruction')
