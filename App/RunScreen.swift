import AudioIO
import SwiftUI

/// The one screen: what this device is, and the Run button.
///
/// Run isn't wired up yet: the checks come from ShowKit's `MixerDiagnostics` (0.8.0) in a later PR. Until then the
/// button is shown, disabled, so the layout is in place.
struct RunScreen: View {
    @State private var device: DeviceFacts?
    private let app = AppFacts.current()

    /// The USB interface the checks will listen to. None yet: the USB checks arrive with ShowKit 0.8.0.
    private let audioDevice: (any AudioIODevice)? = nil

    var body: some View {
        NavigationStack {
            Form {
                Section("This device") {
                    LabeledContent("Device", value: device?.platform ?? "…")
                    LabeledContent("Model", value: device?.modelIdentifier ?? "…")
                    LabeledContent("System", value: device?.osVersion ?? "…")
                }
                Section("Mixer") {
                    LabeledContent("USB audio", value: audioDevice?.name ?? "Not checked yet")
                }
                Section {
                    Button {
                        // Wired up when the checks arrive (ShowKit#71 app PR 5).
                    } label: {
                        Label("Run", systemImage: "play.fill")
                            .frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.borderedProminent)
                    .controlSize(.large)
                    .disabled(true)
                } footer: {
                    Text("The checks aren't in this build yet.")
                }
                Section {
                    Text("MixerCheck \(app.version) (\(app.build)), ShowKit \(app.showKitVersion)")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }
            }
            .formStyle(.grouped)
            .navigationTitle("MixerCheck")
        }
        .onAppear { device = DeviceFacts.current() }
    }
}

#Preview {
    RunScreen()
}
