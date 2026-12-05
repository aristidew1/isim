// isim Foundation: Swift conveniences for NSPredicate / NSExpression (format strings with Swift arguments).
// Swift's #Predicate macro (Foundation.Predicate) is not available on isim.

extension NSPredicate {
    public convenience init(format predicateFormat: String, _ args: CVarArg...) {
        self.init(format: predicateFormat, argumentArray: args.map { _isimPredicateArgument($0) })
    }
}
extension NSExpression {
    public convenience init(format expressionFormat: String, _ args: CVarArg...) {
        self.init(format: expressionFormat, argumentArray: args.map { _isimPredicateArgument($0) })
    }
}
/// Swift values passed to format strings, as the Objective-C objects the parser expects.
func _isimPredicateArgument(_ v: CVarArg) -> Any {
    // an object is passed as itself, as a C variadic argument would be: an NSDecimalNumber stays 4.5 (it must not go
    // through the numeric cases below, which a cast from NSNumber can match)
    if type(of: v) is AnyObject.Type { return v }
    switch v {
    case let s as String: return s as NSString
    case let i as Int: return NSNumber(value: i)
    case let i as Int32: return NSNumber(value: i)
    case let i as Int64: return NSNumber(value: i)
    case let u as UInt: return NSNumber(value: u)
    case let d as Double: return NSNumber(value: d)
    case let f as Float: return NSNumber(value: f)
    case let b as Bool: return NSNumber(value: b)
    default: return v
    }
}
