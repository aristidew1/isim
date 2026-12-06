"""Where Apple's SDK declares things, so code that imports only some modules builds (found building
swift-composable-architecture's dependencies, Swift 6 language mode):

- DispatchQueue's Combine scheduler (DispatchQueue.SchedulerTimeType / SchedulerOptions) is in Dispatch: a file that
  imports Combine and Dispatch, not Foundation, can name it in its public API (combine-schedulers' UIScheduler);
- OperationQueue is a Combine scheduler (Foundation), and every scheduler has the repeating
  schedule(after:interval:tolerance:options:_:) (a Scheduler requirement);
- `import Darwin` gives os_unfair_lock (os/lock.h), and `import MachO` the Mach-O structures and dyld's image APIs;
- withAnimation / withTransaction are not isolated to the main actor (callable from a nonisolated context);
- swift-custom-dump's conformances: CMDeviceMotion.SensorLocation, CMFallDetectionEvent (declared, unavailable on iOS),
  a switch over CLRegionState without `@unknown default`, StringProtocol.appending(_:), NSExceptionName.rawValue;
- code of an iOS 13 package: StringProtocol.contains(_:) and Text("literal") need no iOS 16."""
import os
import subprocess

import pytest
from isimtest import ISIM, ROOT

SDK = ROOT / "out/sdk"

SOURCES = {
    "combine_dispatch.swift": """
import Combine
import Dispatch

public struct MainScheduler: Scheduler, Sendable {
    public typealias SchedulerOptions = Never
    public typealias SchedulerTimeType = DispatchQueue.SchedulerTimeType
    public var now: SchedulerTimeType { DispatchQueue.main.now }
    public var minimumTolerance: SchedulerTimeType.Stride { DispatchQueue.main.minimumTolerance }
    public func schedule(options: SchedulerOptions? = nil, _ action: @escaping () -> Void) { DispatchQueue.main.schedule(action) }
    public func schedule(after date: SchedulerTimeType, tolerance: SchedulerTimeType.Stride, options: SchedulerOptions? = nil,
                         _ action: @escaping () -> Void) {
        DispatchQueue.main.schedule(after: date, tolerance: tolerance, options: nil, action)
    }
    public func schedule(after date: SchedulerTimeType, interval: SchedulerTimeType.Stride, tolerance: SchedulerTimeType.Stride,
                         options: SchedulerOptions? = nil, _ action: @escaping () -> Void) -> any Cancellable {
        DispatchQueue.main.schedule(after: date, interval: interval, tolerance: tolerance, options: nil, action)
    }
}
public let options = DispatchQueue.SchedulerOptions(qos: .userInitiated, flags: [], group: nil)
public let stride: DispatchQueue.SchedulerTimeType.Stride = .init(.milliseconds(3))
""",
    "operation_queue.swift": """
import Foundation
import Combine

func repeating<S: Scheduler>(_ s: S) -> any Cancellable { s.schedule(after: s.now, interval: .seconds(1)) {} }
func uses() {
    let q = OperationQueue()
    let t: OperationQueue.SchedulerTimeType = q.now
    let _: TimeInterval = OperationQueue.SchedulerTimeType.Stride.milliseconds(5).timeInterval
    q.schedule(after: t.advanced(by: 0.5)) {}
    _ = repeating(q)
    _ = repeating(RunLoop.main)
    _ = repeating(DispatchQueue.main)
    _ = Just(1).delay(for: .milliseconds(1), scheduler: q)
}
""",
    "darwin_lock.swift": """
import Darwin

final class Lock {
    let l: os_unfair_lock_t = {
        let p = UnsafeMutablePointer<os_unfair_lock_s>.allocate(capacity: 1)
        p.initialize(to: os_unfair_lock())
        return p
    }()
    func with<T>(_ body: () -> T) -> T {
        os_unfair_lock_lock(l); defer { os_unfair_lock_unlock(l) }
        _ = os_unfair_lock_trylock(l)
        return body()
    }
}
""",
    "macho.swift": """
import MachO

func segments() -> Int {
    var n = 0
    for i in 0..<_dyld_image_count() {
        guard let header = _dyld_get_image_header(i) else { continue }
        let mh = UnsafeRawPointer(header).load(as: mach_header_64.self)
        var cmd = UnsafeRawPointer(header).advanced(by: MemoryLayout<mach_header_64>.size)
        for _ in 0..<mh.ncmds {
            let lc = cmd.load(as: load_command.self)
            if lc.cmd == LC_SEGMENT_64 { n += Int(cmd.load(as: segment_command_64.self).vmsize > 0 ? 1 : 0) }
            cmd = cmd.advanced(by: Int(lc.cmdsize))
        }
        _ = _dyld_get_image_vmaddr_slide(i)
    }
    return n
}
""",
    "custom_dump_conformances.swift": """
import CoreLocation
import CoreMotion
import Foundation

protocol Described { var described: String { get } }
extension CMDeviceMotion.SensorLocation: Described {
    var described: String {
        switch self {
        case .default: return "default"
        case .headphoneLeft: return "left"
        case .headphoneRight: return "right"
        @unknown default: return "\\(rawValue)"
        }
    }
}
@available(iOS, unavailable)
extension CMFallDetectionEvent.UserResolution: Described {
    var described: String { "\\(rawValue)" }
}
extension CLRegionState: Described {
    var described: String {
        switch self {
        case .inside: return "inside"
        case .outside: return "outside"
        case .unknown: return "unknown"
        }
    }
}
extension NSExceptionName: Described { var described: String { rawValue } }
func values() -> [String] {
    let name: NSExceptionName = .invalidArgumentException
    return ["a".appending("b").appending(Substring("c")), name.rawValue]
}
""",
    "animation_nonisolated.swift": """
import SwiftUI

nonisolated func changeLater(_ animation: Animation?, _ action: () -> Void) {
    withAnimation(animation) { action() }
    withTransaction(Transaction(animation: animation)) { action() }
    withTransaction(\\.disablesAnimations, true) { action() }
}
""",
    # a package whose minimum is iOS 13 (isim build compiles it at that deployment target): Foundation's
    # StringProtocol.contains(_:) (every iOS; the standard library's Collection.contains(_:) is iOS 16), and
    # Text("literal") is a LocalizedStringKey text (Text(LocalizedStringResource) is iOS 16 and not preferred)
    "ios13_package.swift": """
import Foundation
import SwiftUI

func outsideTests(_ stack: [String]) -> Bool { stack.allSatisfy { !$0.contains("  XCTestCore ") } }
struct Failure: View { var body: some View { Text("Preview Trait Failure") } }
""",
}
MIN_IOS = {"ios13_package.swift": "13.0"}


@pytest.mark.parametrize("name", sorted(SOURCES))
def test_typechecks_in_swift6(tmp_path, name):
    if subprocess.run([str(ISIM), "toolchain", "which"], capture_output=True).returncode \
            or not (SDK / "usr/lib/swift/SwiftUI.swiftmodule").is_dir():
        pytest.skip("the Swift toolchain (isim toolchain status) or the Swift overlays are not available")
    f = tmp_path / name
    f.write_text(SOURCES[name])
    env = dict(os.environ, **({"ISIM_MIN_IOS": MIN_IOS[name]} if name in MIN_IOS else {}))
    p = subprocess.run([str(ISIM), "swiftc", "-typecheck", "-parse-as-library", "-swift-version", "6", str(f)], cwd=tmp_path,
                       env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    assert p.returncode == 0, p.stdout[-4000:]
