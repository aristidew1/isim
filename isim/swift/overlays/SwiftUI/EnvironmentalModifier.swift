// isim SwiftUI: EnvironmentalModifier, a modifier that becomes another modifier once it sees the environment of the
// view it modifies (Apple: resolve(in:) runs with the view's environment each time the view evaluates).
import UIKit

/// A modifier that must resolve to a concrete modifier in an environment before use.
@MainActor @preconcurrency public protocol EnvironmentalModifier: ViewModifier where Body == Never {
    /// The type of modifier to use after being resolved.
    associatedtype ResolvedModifier: ViewModifier
    /// Resolve to a concrete modifier in the given `environment`.
    func resolve(in environment: EnvironmentValues) -> ResolvedModifier
}
extension EnvironmentalModifier {
    public func body(content: Content) -> Never { fatalError("EnvironmentalModifier has no body: it resolves to another modifier") }
}

/// Called by ModifiedContent for EnvironmentalModifier modifiers: the modifier resolved in the view's environment,
/// applied to the content.
@MainActor func _environmentalModifierNode<C: View>(_ modifier: any EnvironmentalModifier, _ content: C, _ ctx: _Context) -> _Node {
    func apply<M: EnvironmentalModifier>(_ m: M) -> _Node {
        _resolve(ModifiedContent(content: content, modifier: m.resolve(in: ctx.environment)), ctx.child("resolved"))
    }
    return apply(modifier)
}
