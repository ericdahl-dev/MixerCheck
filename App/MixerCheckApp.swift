import SwiftUI

@main
struct MixerCheckApp: App {
    var body: some Scene {
        WindowGroup {
            RunScreen()
            #if os(macOS)
            .frame(minWidth: 480, minHeight: 520)
            #endif
        }
        #if os(macOS)
        .defaultSize(width: 560, height: 640)
        #endif
    }
}
