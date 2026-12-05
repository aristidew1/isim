// A Swift-only static library whose API Objective-C code uses through the generated SwiftLib-Swift.h.
import Foundation

@objc(SLGreeter) public final class Greeter: NSObject {
    @objc public static func greeting(_ name: String) -> String { "Hello, \(name), from Swift" }
}
