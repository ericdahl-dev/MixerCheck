import Foundation
#if os(iOS)
import UIKit
#endif

/// What the Run screen says about the device it runs on: the platform, the model identifier and the OS version.
///
/// A stand-in until ShowKit's `MixerDiagnostics` (0.8.0) brings `DeviceFacts` and `DeviceFactsSource`; then this file
/// goes. Read once on the main actor, when the screen appears.
struct DeviceFacts: Equatable, Sendable {
    var platform: String
    var modelIdentifier: String
    var osVersion: String

    @MainActor
    static func current() -> DeviceFacts {
        DeviceFacts(platform: platformName(), modelIdentifier: modelIdentifier(), osVersion: osVersion())
    }

    @MainActor
    private static func platformName() -> String {
        #if os(macOS)
        return "Mac"
        #elseif os(iOS)
        switch UIDevice.current.userInterfaceIdiom {
        case .pad: return "iPad"
        case .phone: return "iPhone"
        case .mac: return "Mac"
        default: return "Unknown"
        }
        #else
        return "Unknown"
        #endif
    }

    /// `iPhone17,1`, `Mac16,10` and so on. In the Simulator, the simulated model's identifier.
    private static func modelIdentifier() -> String {
        #if targetEnvironment(simulator)
        if let simulated = ProcessInfo.processInfo.environment["SIMULATOR_MODEL_IDENTIFIER"] { return simulated }
        #endif
        #if os(macOS)
        var size = 0
        guard sysctlbyname("hw.model", nil, &size, nil, 0) == 0, size > 0 else { return "Unknown" }
        var bytes = [CChar](repeating: 0, count: size)
        guard sysctlbyname("hw.model", &bytes, &size, nil, 0) == 0 else { return "Unknown" }
        return String(decoding: bytes.prefix { $0 != 0 }.map { UInt8(bitPattern: $0) }, as: UTF8.self)
        #else
        var info = utsname()
        uname(&info)
        let machine = withUnsafeBytes(of: &info.machine) { raw in
            String(decoding: raw.prefix { $0 != 0 }, as: UTF8.self)
        }
        return machine.isEmpty ? "Unknown" : machine
        #endif
    }

    private static func osVersion() -> String {
        let version = ProcessInfo.processInfo.operatingSystemVersion
        #if os(macOS)
        let name = "macOS"
        #else
        let name = "iOS"
        #endif
        return "\(name) \(version.majorVersion).\(version.minorVersion).\(version.patchVersion)"
    }
}

/// The app's own version, build and the ShowKit version it is pinned to, from Info.plist.
struct AppFacts: Equatable, Sendable {
    var version: String
    var build: String
    var showKitVersion: String

    static func current(bundle: Bundle = .main) -> AppFacts {
        func value(_ key: String) -> String { bundle.object(forInfoDictionaryKey: key) as? String ?? "?" }
        return AppFacts(
            version: value("CFBundleShortVersionString"),
            build: value("CFBundleVersion"),
            showKitVersion: value("MCShowKitVersion"))
    }
}
