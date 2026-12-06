// isim UIKit overlay: UIKit's configuration values (self-authored).
// On iOS, UIListContentConfiguration (with its TextProperties and ImageProperties), UIBackgroundConfiguration,
// UIShadowProperties, UIListSeparatorConfiguration, UICollectionLayoutListConfiguration, UIContentUnavailableConfiguration
// (with its ImageProperties, TextProperties and ButtonProperties) and UIContentUnavailableConfigurationState are Swift
// structs: Objective-C has classes of the same names, which Apple's API notes bridge to the structs (SwiftBridge). isim
// does the same: Swift sees the classes as __UIListContentConfiguration ... (swift_bridge in the headers), and each value
// keeps one of those objects as copy-on-write storage. The object is copied when a value that shares it changes, when it
// is handed to Objective-C (a cell keeps its own copy) and when it comes back, so a copy of a configuration never changes
// with the original.
import ObjectiveC

/// the object behind configuration values: shared by the values copied from each other until one of them changes
final class _IsimConfigurationStorage<Object: NSObject> {
    let object: Object
    init(_ object: Object) { self.object = object }
}
/// the object a value may change: its own, copied first while other values share it
@inline(__always)
func _isimUnique<Object: NSObject>(_ storage: inout _IsimConfigurationStorage<Object>) -> Object {
    if !isKnownUniquelyReferenced(&storage) { storage = _IsimConfigurationStorage(storage.object.copy() as! Object) }
    return storage.object
}
/// "Type(label: value, ...)", from a configuration's mirror (its description, as Swift prints a struct)
func _isimDescription(_ mirror: Mirror) -> String {
    "\(mirror.subjectType)(" + mirror.children.map { "\($0.label ?? "_"): \(String(describing: $0.value))" }.joined(separator: ", ") + ")"
}
extension UIConfigurationColorTransformer {
    /// the transformer as the Objective-C block the configuration objects keep
    var _isimBlock: (UIColor) -> UIColor { let t = transform; return { t($0) } }
}

// MARK: - UIListContentConfiguration
@available(iOS 14.0, *)
public struct UIListContentConfiguration: UIContentConfiguration, Hashable, CustomStringConvertible, CustomDebugStringConvertible,
                                          CustomReflectable {
    var _storage: _IsimConfigurationStorage<__UIListContentConfiguration>
    /// a value over `object`, which no one else may keep (a fresh object or a copy)
    init(_object object: __UIListContentConfiguration) { _storage = _IsimConfigurationStorage(object) }
    var _o: __UIListContentConfiguration { _storage.object }
    mutating func _w() -> __UIListContentConfiguration { _isimUnique(&_storage) }

    // MARK: styles
    public static func cell() -> UIListContentConfiguration { .init(_object: .cell()) }
    public static func subtitleCell() -> UIListContentConfiguration { .init(_object: .subtitleCell()) }
    public static func valueCell() -> UIListContentConfiguration { .init(_object: .valueCell()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIListContentConfiguration.cell() instead")
    public static func sidebarCell() -> UIListContentConfiguration { .init(_object: .sidebarCell()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIListContentConfiguration.subtitleCell() instead")
    public static func sidebarSubtitleCell() -> UIListContentConfiguration { .init(_object: .sidebarSubtitleCell()) }
    public static func accompaniedSidebarCell() -> UIListContentConfiguration { .init(_object: .accompaniedSidebarCell()) }
    public static func accompaniedSidebarSubtitleCell() -> UIListContentConfiguration { .init(_object: .accompaniedSidebarSubtitleCell()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIListContentConfiguration.header() instead")
    public static func plainHeader() -> UIListContentConfiguration { .init(_object: .plainHeader()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIListContentConfiguration.footer() instead")
    public static func plainFooter() -> UIListContentConfiguration { .init(_object: .plainFooter()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIListContentConfiguration.header() instead")
    public static func groupedHeader() -> UIListContentConfiguration { .init(_object: .groupedHeader()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIListContentConfiguration.footer() instead")
    public static func groupedFooter() -> UIListContentConfiguration { .init(_object: .groupedFooter()) }
    @available(iOS 15.0, *)
    public static func prominentInsetGroupedHeader() -> UIListContentConfiguration { .init(_object: .prominentInsetGroupedHeader()) }
    @available(iOS 15.0, *)
    public static func extraProminentInsetGroupedHeader() -> UIListContentConfiguration { .init(_object: .extraProminentInsetGroupedHeader()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIListContentConfiguration.header() instead")
    public static func sidebarHeader() -> UIListContentConfiguration { .init(_object: .sidebarHeader()) }
    @available(iOS 18.0, *)
    public static func header() -> UIListContentConfiguration { .init(_object: .header()) }
    @available(iOS 18.0, *)
    public static func footer() -> UIListContentConfiguration { .init(_object: .footer()) }

    // MARK: content
    public var image: UIImage? { get { _o.image } set { _w().image = newValue } }
    public var imageProperties: ImageProperties {
        get { ImageProperties(_object: _o.imageProperties.copy() as! __UIListContentImageProperties) }
        set { _w()._isim_setImageProperties(newValue._o) }
    }
    public var text: String? { get { _o.text } set { _w().text = newValue } }
    public var attributedText: NSAttributedString? { get { _o.attributedText } set { _w().attributedText = newValue } }
    public var textProperties: TextProperties {
        get { TextProperties(_object: _o.textProperties.copy() as! __UIListContentTextProperties) }
        set { _w()._isim_setTextProperties(newValue._o) }
    }
    public var secondaryText: String? { get { _o.secondaryText } set { _w().secondaryText = newValue } }
    public var secondaryAttributedText: NSAttributedString? { get { _o.secondaryAttributedText } set { _w().secondaryAttributedText = newValue } }
    public var secondaryTextProperties: TextProperties {
        get { TextProperties(_object: _o.secondaryTextProperties.copy() as! __UIListContentTextProperties) }
        set { _w()._isim_setSecondaryTextProperties(newValue._o) }
    }

    // MARK: layout
    public var axesPreservingSuperviewLayoutMargins: UIAxis {
        get { _o.axesPreservingSuperviewLayoutMargins } set { _w().axesPreservingSuperviewLayoutMargins = newValue }
    }
    public var directionalLayoutMargins: NSDirectionalEdgeInsets { get { _o.directionalLayoutMargins } set { _w().directionalLayoutMargins = newValue } }
    public var prefersSideBySideTextAndSecondaryText: Bool {
        get { _o.prefersSideBySideTextAndSecondaryText } set { _w().prefersSideBySideTextAndSecondaryText = newValue }
    }
    public var imageToTextPadding: CGFloat { get { _o.imageToTextPadding } set { _w().imageToTextPadding = newValue } }
    public var textToSecondaryTextHorizontalPadding: CGFloat {
        get { _o.textToSecondaryTextHorizontalPadding } set { _w().textToSecondaryTextHorizontalPadding = newValue }
    }
    public var textToSecondaryTextVerticalPadding: CGFloat {
        get { _o.textToSecondaryTextVerticalPadding } set { _w().textToSecondaryTextVerticalPadding = newValue }
    }
    @available(iOS 18.0, *)
    public var alpha: CGFloat { get { _o.alpha } set { _w().alpha = newValue } }

    // MARK: UIContentConfiguration
    @MainActor public func makeContentView() -> UIView & UIContentView { UIListContentView(configuration: self) }
    /// isim: list content has no state-dependent styling of its own yet; the configuration comes back unchanged
    public func updated(for state: UIConfigurationState) -> UIListContentConfiguration { self }

    // MARK: Hashable, descriptions
    public static func == (a: UIListContentConfiguration, b: UIListContentConfiguration) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
    public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
    public var customMirror: Mirror {
        Mirror(self, children: ["text": text as Any, "secondaryText": secondaryText as Any, "image": image as Any,
                                "textProperties": textProperties, "secondaryTextProperties": secondaryTextProperties,
                                "imageProperties": imageProperties, "directionalLayoutMargins": directionalLayoutMargins,
                                "axesPreservingSuperviewLayoutMargins": axesPreservingSuperviewLayoutMargins,
                                "prefersSideBySideTextAndSecondaryText": prefersSideBySideTextAndSecondaryText,
                                "imageToTextPadding": imageToTextPadding, "textToSecondaryTextHorizontalPadding": textToSecondaryTextHorizontalPadding,
                                "textToSecondaryTextVerticalPadding": textToSecondaryTextVerticalPadding], displayStyle: .struct)
    }
    public var description: String { _isimDescription(customMirror) }
    public var debugDescription: String { description }

    // MARK: - TextProperties
    public struct TextProperties: Hashable, CustomStringConvertible, CustomDebugStringConvertible, CustomReflectable {
        // ObjC enums cannot be imported two levels deep (NS_SWIFT_NAME(A.B.C)): Apple's nested names as typealiases
        public typealias TextAlignment = UIListContentTextAlignment
        public typealias TextTransform = UIListContentTextTransform
        var _storage: _IsimConfigurationStorage<__UIListContentTextProperties>
        init(_object object: __UIListContentTextProperties) { _storage = _IsimConfigurationStorage(object) }
        var _o: __UIListContentTextProperties { _storage.object }
        mutating func _w() -> __UIListContentTextProperties { _isimUnique(&_storage) }

        public var font: UIFont { get { _o.font } set { _w().font = newValue } }
        public var color: UIColor { get { _o.color } set { _w().color = newValue } }
        public var colorTransformer: UIConfigurationColorTransformer? {
            get { _o.__colorTransformer.map { UIConfigurationColorTransformer($0) } }
            set { _w().__colorTransformer = newValue?._isimBlock }
        }
        public func resolvedColor() -> UIColor { _o.resolvedColor() }
        public var alignment: TextAlignment { get { _o.alignment } set { _w().alignment = newValue } }
        public var lineBreakMode: NSLineBreakMode { get { _o.lineBreakMode } set { _w().lineBreakMode = newValue } }
        public var numberOfLines: Int { get { _o.numberOfLines } set { _w().numberOfLines = newValue } }
        public var adjustsFontSizeToFitWidth: Bool { get { _o.adjustsFontSizeToFitWidth } set { _w().adjustsFontSizeToFitWidth = newValue } }
        public var minimumScaleFactor: CGFloat { get { _o.minimumScaleFactor } set { _w().minimumScaleFactor = newValue } }
        public var allowsDefaultTighteningForTruncation: Bool {
            get { _o.allowsDefaultTighteningForTruncation } set { _w().allowsDefaultTighteningForTruncation = newValue }
        }
        public var adjustsFontForContentSizeCategory: Bool {
            get { _o.adjustsFontForContentSizeCategory } set { _w().adjustsFontForContentSizeCategory = newValue }
        }
        public var transform: TextTransform { get { _o.transform } set { _w().transform = newValue } }
        public var showsExpansionTextWhenTruncated: Bool {
            get { _o.showsExpansionTextWhenTruncated } set { _w().showsExpansionTextWhenTruncated = newValue }
        }

        public static func == (a: TextProperties, b: TextProperties) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
        public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
        public var customMirror: Mirror {
            Mirror(self, children: ["font": font, "color": color, "alignment": alignment, "lineBreakMode": lineBreakMode,
                                    "numberOfLines": numberOfLines, "transform": transform], displayStyle: .struct)
        }
        public var description: String { _isimDescription(customMirror) }
        public var debugDescription: String { description }
    }

    // MARK: - ImageProperties
    public struct ImageProperties: Hashable, CustomStringConvertible, CustomDebugStringConvertible, CustomReflectable {
        /// the system's standard size for list images (pass it as reservedLayoutSize or maximumSize)
        public static let standardDimension: CGFloat = UIListContentImageStandardDimension
        var _storage: _IsimConfigurationStorage<__UIListContentImageProperties>
        init(_object object: __UIListContentImageProperties) { _storage = _IsimConfigurationStorage(object) }
        var _o: __UIListContentImageProperties { _storage.object }
        mutating func _w() -> __UIListContentImageProperties { _isimUnique(&_storage) }

        public var preferredSymbolConfiguration: UIImage.SymbolConfiguration? {
            get { _o.preferredSymbolConfiguration } set { _w().preferredSymbolConfiguration = newValue }
        }
        public var tintColor: UIColor? { get { _o.tintColor } set { _w().tintColor = newValue } }
        public var tintColorTransformer: UIConfigurationColorTransformer? {
            get { _o.__tintColorTransformer.map { UIConfigurationColorTransformer($0) } }
            set { _w().__tintColorTransformer = newValue?._isimBlock }
        }
        public func resolvedTintColor(for tintColor: UIColor) -> UIColor { _o.resolvedTintColor(for: tintColor) }
        public var cornerRadius: CGFloat { get { _o.cornerRadius } set { _w().cornerRadius = newValue } }
        public var maximumSize: CGSize { get { _o.maximumSize } set { _w().maximumSize = newValue } }
        public var reservedLayoutSize: CGSize { get { _o.reservedLayoutSize } set { _w().reservedLayoutSize = newValue } }
        public var accessibilityIgnoresInvertColors: Bool {
            get { _o.accessibilityIgnoresInvertColors } set { _w().accessibilityIgnoresInvertColors = newValue }
        }
        @available(iOS 18.0, *)
        public var strokeColor: UIColor? { get { _o.strokeColor } set { _w().strokeColor = newValue } }
        @available(iOS 18.0, *)
        public var strokeColorTransformer: UIConfigurationColorTransformer? {
            get { _o.__strokeColorTransformer.map { UIConfigurationColorTransformer($0) } }
            set { _w().__strokeColorTransformer = newValue?._isimBlock }
        }
        @available(iOS 18.0, *)
        public var strokeWidth: CGFloat { get { _o.strokeWidth } set { _w().strokeWidth = newValue } }
        @available(iOS 18.0, *)
        public func resolvedStrokeColor(for tintColor: UIColor) -> UIColor { _o.resolvedStrokeColor(for: tintColor) }

        public static func == (a: ImageProperties, b: ImageProperties) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
        public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
        public var customMirror: Mirror {
            Mirror(self, children: ["tintColor": tintColor as Any, "cornerRadius": cornerRadius, "maximumSize": maximumSize,
                                    "reservedLayoutSize": reservedLayoutSize], displayStyle: .struct)
        }
        public var description: String { _isimDescription(customMirror) }
        public var debugDescription: String { description }
    }
}
@available(iOS 14.0, *)
extension UIListContentConfiguration: _ObjectiveCBridgeable {
    public typealias _ObjectiveCType = __UIListContentConfiguration
    public func _bridgeToObjectiveC() -> __UIListContentConfiguration { _o.copy() as! __UIListContentConfiguration }
    public static func _forceBridgeFromObjectiveC(_ o: __UIListContentConfiguration, result: inout UIListContentConfiguration?) {
        result = UIListContentConfiguration(_object: o.copy() as! __UIListContentConfiguration)
    }
    public static func _conditionallyBridgeFromObjectiveC(_ o: __UIListContentConfiguration, result: inout UIListContentConfiguration?) -> Bool {
        _forceBridgeFromObjectiveC(o, result: &result); return true
    }
    public static func _unconditionallyBridgeFromObjectiveC(_ o: __UIListContentConfiguration?) -> UIListContentConfiguration {
        o.map { UIListContentConfiguration(_object: $0.copy() as! __UIListContentConfiguration) } ?? .cell()
    }
}

// MARK: - UIBackgroundConfiguration
@available(iOS 14.0, *)
public struct UIBackgroundConfiguration: Hashable, CustomStringConvertible, CustomDebugStringConvertible, CustomReflectable {
    var _storage: _IsimConfigurationStorage<__UIBackgroundConfiguration>
    init(_object object: __UIBackgroundConfiguration) { _storage = _IsimConfigurationStorage(object) }
    var _o: __UIBackgroundConfiguration { _storage.object }
    mutating func _w() -> __UIBackgroundConfiguration { _isimUnique(&_storage) }

    // MARK: styles
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIBackgroundConfiguration.listCell() instead")
    public static func listPlainCell() -> UIBackgroundConfiguration { .init(_object: .listPlainCell()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIBackgroundConfiguration.listCell() instead")
    public static func listGroupedCell() -> UIBackgroundConfiguration { .init(_object: .listGroupedCell()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIBackgroundConfiguration.listCell() instead")
    public static func listSidebarCell() -> UIBackgroundConfiguration { .init(_object: .listSidebarCell()) }
    public static func listAccompaniedSidebarCell() -> UIBackgroundConfiguration { .init(_object: .listAccompaniedSidebarCell()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIBackgroundConfiguration.listHeader() or listFooter() instead")
    public static func listPlainHeaderFooter() -> UIBackgroundConfiguration { .init(_object: .listPlainHeaderFooter()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIBackgroundConfiguration.listHeader() or listFooter() instead")
    public static func listGroupedHeaderFooter() -> UIBackgroundConfiguration { .init(_object: .listGroupedHeaderFooter()) }
    @available(iOS, introduced: 14.0, deprecated: 18.0, message: "Use UIBackgroundConfiguration.listHeader() instead")
    public static func listSidebarHeader() -> UIBackgroundConfiguration { .init(_object: .listSidebarHeader()) }
    public static func clear() -> UIBackgroundConfiguration { .init(_object: .clear()) }
    @available(iOS 18.0, *)
    public static func listCell() -> UIBackgroundConfiguration { .init(_object: .listCell()) }
    @available(iOS 18.0, *)
    public static func listHeader() -> UIBackgroundConfiguration { .init(_object: .listHeader()) }
    @available(iOS 18.0, *)
    public static func listFooter() -> UIBackgroundConfiguration { .init(_object: .listFooter()) }

    // MARK: values
    public var customView: UIView? { get { _o.customView } set { _w().customView = newValue } }
    public var cornerRadius: CGFloat { get { _o.cornerRadius } set { _w().cornerRadius = newValue } }
    public var backgroundInsets: NSDirectionalEdgeInsets { get { _o.backgroundInsets } set { _w().backgroundInsets = newValue } }
    public var edgesAddingLayoutMarginsToBackgroundInsets: NSDirectionalRectEdge {
        get { _o.edgesAddingLayoutMarginsToBackgroundInsets } set { _w().edgesAddingLayoutMarginsToBackgroundInsets = newValue }
    }
    public var backgroundColor: UIColor? { get { _o.backgroundColor } set { _w().backgroundColor = newValue } }
    public var backgroundColorTransformer: UIConfigurationColorTransformer? {
        get { _o.__backgroundColorTransformer.map { UIConfigurationColorTransformer($0) } }
        set { _w().__backgroundColorTransformer = newValue?._isimBlock }
    }
    public func resolvedBackgroundColor(for tintColor: UIColor) -> UIColor { _o.resolvedBackgroundColor(for: tintColor) }
    public var visualEffect: UIVisualEffect? { get { _o.visualEffect } set { _w().visualEffect = newValue } }
    @available(iOS 18.0, *)
    public var shadowProperties: UIShadowProperties { get { _o.shadowProperties } set { _w().shadowProperties = newValue } }
    public var strokeColor: UIColor? { get { _o.strokeColor } set { _w().strokeColor = newValue } }
    public var strokeColorTransformer: UIConfigurationColorTransformer? {
        get { _o.__strokeColorTransformer.map { UIConfigurationColorTransformer($0) } }
        set { _w().__strokeColorTransformer = newValue?._isimBlock }
    }
    public func resolvedStrokeColor(for tintColor: UIColor) -> UIColor { _o.resolvedStrokeColor(for: tintColor) }
    public var strokeWidth: CGFloat { get { _o.strokeWidth } set { _w().strokeWidth = newValue } }
    public var strokeOutset: CGFloat { get { _o.strokeOutset } set { _w().strokeOutset = newValue } }
    @available(iOS 15.0, *)
    public var image: UIImage? { get { _o.image } set { _w().image = newValue } }
    @available(iOS 15.0, *)
    public var imageContentMode: UIView.ContentMode { get { _o.imageContentMode } set { _w().imageContentMode = newValue } }

    /// isim: backgrounds have no state-dependent styling of their own yet (the cells draw selection); unchanged
    public func updated(for state: UIConfigurationState) -> UIBackgroundConfiguration { self }

    public static func == (a: UIBackgroundConfiguration, b: UIBackgroundConfiguration) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
    public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
    public var customMirror: Mirror {
        Mirror(self, children: ["backgroundColor": backgroundColor as Any, "cornerRadius": cornerRadius, "backgroundInsets": backgroundInsets,
                                "strokeColor": strokeColor as Any, "strokeWidth": strokeWidth, "strokeOutset": strokeOutset,
                                "customView": customView as Any, "visualEffect": visualEffect as Any], displayStyle: .struct)
    }
    public var description: String { _isimDescription(customMirror) }
    public var debugDescription: String { description }
}
@available(iOS 14.0, *)
extension UIBackgroundConfiguration: _ObjectiveCBridgeable {
    public typealias _ObjectiveCType = __UIBackgroundConfiguration
    public func _bridgeToObjectiveC() -> __UIBackgroundConfiguration { _o.copy() as! __UIBackgroundConfiguration }
    public static func _forceBridgeFromObjectiveC(_ o: __UIBackgroundConfiguration, result: inout UIBackgroundConfiguration?) {
        result = UIBackgroundConfiguration(_object: o.copy() as! __UIBackgroundConfiguration)
    }
    public static func _conditionallyBridgeFromObjectiveC(_ o: __UIBackgroundConfiguration, result: inout UIBackgroundConfiguration?) -> Bool {
        _forceBridgeFromObjectiveC(o, result: &result); return true
    }
    public static func _unconditionallyBridgeFromObjectiveC(_ o: __UIBackgroundConfiguration?) -> UIBackgroundConfiguration {
        o.map { UIBackgroundConfiguration(_object: $0.copy() as! __UIBackgroundConfiguration) } ?? .clear()
    }
}

// MARK: - UIShadowProperties
/// the shadow a background configuration draws (iOS 18)
@available(iOS 18.0, *)
public struct UIShadowProperties: Hashable, CustomStringConvertible, CustomDebugStringConvertible, CustomReflectable {
    var _storage: _IsimConfigurationStorage<__UIShadowProperties>
    init(_object object: __UIShadowProperties) { _storage = _IsimConfigurationStorage(object) }
    var _o: __UIShadowProperties { _storage.object }
    mutating func _w() -> __UIShadowProperties { _isimUnique(&_storage) }

    public var color: UIColor { get { _o.color } set { _w().color = newValue } }
    public var opacity: CGFloat { get { _o.opacity } set { _w().opacity = newValue } }
    public var radius: CGFloat { get { _o.radius } set { _w().radius = newValue } }
    public var offset: CGSize { get { _o.offset } set { _w().offset = newValue } }
    public var path: UIBezierPath? { get { _o.path } set { _w().path = newValue } }

    public static func == (a: UIShadowProperties, b: UIShadowProperties) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
    public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
    public var customMirror: Mirror {
        Mirror(self, children: ["color": color, "opacity": opacity, "radius": radius, "offset": offset, "path": path as Any], displayStyle: .struct)
    }
    public var description: String { _isimDescription(customMirror) }
    public var debugDescription: String { description }
}
@available(iOS 18.0, *)
extension UIShadowProperties: _ObjectiveCBridgeable {
    public typealias _ObjectiveCType = __UIShadowProperties
    public func _bridgeToObjectiveC() -> __UIShadowProperties { _o.copy() as! __UIShadowProperties }
    public static func _forceBridgeFromObjectiveC(_ o: __UIShadowProperties, result: inout UIShadowProperties?) {
        result = UIShadowProperties(_object: o.copy() as! __UIShadowProperties)
    }
    public static func _conditionallyBridgeFromObjectiveC(_ o: __UIShadowProperties, result: inout UIShadowProperties?) -> Bool {
        _forceBridgeFromObjectiveC(o, result: &result); return true
    }
    public static func _unconditionallyBridgeFromObjectiveC(_ o: __UIShadowProperties?) -> UIShadowProperties {
        UIShadowProperties(_object: (o?.copy() as? __UIShadowProperties) ?? __UIShadowProperties())
    }
}

// MARK: - UIListSeparatorConfiguration
/// a list row's top and bottom separators: visibility, insets (automaticInsets: the row's own), colours (iOS 14.5)
@available(iOS 14.5, *)
public struct UIListSeparatorConfiguration: Hashable, CustomStringConvertible, CustomDebugStringConvertible, CustomReflectable {
    public typealias Visibility = __UIListSeparatorConfiguration.Visibility
    /// insets that follow the row's content (the default)
    public static let automaticInsets: NSDirectionalEdgeInsets = __UIListSeparatorConfiguration.automaticInsets
    var _storage: _IsimConfigurationStorage<__UIListSeparatorConfiguration>
    init(_object object: __UIListSeparatorConfiguration) { _storage = _IsimConfigurationStorage(object) }
    var _o: __UIListSeparatorConfiguration { _storage.object }
    mutating func _w() -> __UIListSeparatorConfiguration { _isimUnique(&_storage) }

    public init(listAppearance: UICollectionLayoutListConfiguration.Appearance) {
        _storage = _IsimConfigurationStorage(__UIListSeparatorConfiguration(listAppearance: listAppearance))
    }
    public var topSeparatorVisibility: Visibility { get { _o.topSeparatorVisibility } set { _w().topSeparatorVisibility = newValue } }
    public var bottomSeparatorVisibility: Visibility { get { _o.bottomSeparatorVisibility } set { _w().bottomSeparatorVisibility = newValue } }
    public var topSeparatorInsets: NSDirectionalEdgeInsets { get { _o.topSeparatorInsets } set { _w().topSeparatorInsets = newValue } }
    public var bottomSeparatorInsets: NSDirectionalEdgeInsets { get { _o.bottomSeparatorInsets } set { _w().bottomSeparatorInsets = newValue } }
    public var color: UIColor { get { _o.color } set { _w().color = newValue } }
    public var multipleSelectionColor: UIColor { get { _o.multipleSelectionColor } set { _w().multipleSelectionColor = newValue } }
    public var visualEffect: UIVisualEffect? { get { _o.visualEffect } set { _w().visualEffect = newValue } }

    public static func == (a: UIListSeparatorConfiguration, b: UIListSeparatorConfiguration) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
    public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
    public var customMirror: Mirror {
        Mirror(self, children: ["topSeparatorVisibility": topSeparatorVisibility, "bottomSeparatorVisibility": bottomSeparatorVisibility,
                                "topSeparatorInsets": topSeparatorInsets, "bottomSeparatorInsets": bottomSeparatorInsets, "color": color,
                                "multipleSelectionColor": multipleSelectionColor], displayStyle: .struct)
    }
    public var description: String { _isimDescription(customMirror) }
    public var debugDescription: String { description }
}
@available(iOS 14.5, *)
extension UIListSeparatorConfiguration: _ObjectiveCBridgeable {
    public typealias _ObjectiveCType = __UIListSeparatorConfiguration
    public func _bridgeToObjectiveC() -> __UIListSeparatorConfiguration { _o.copy() as! __UIListSeparatorConfiguration }
    public static func _forceBridgeFromObjectiveC(_ o: __UIListSeparatorConfiguration, result: inout UIListSeparatorConfiguration?) {
        result = UIListSeparatorConfiguration(_object: o.copy() as! __UIListSeparatorConfiguration)
    }
    public static func _conditionallyBridgeFromObjectiveC(_ o: __UIListSeparatorConfiguration, result: inout UIListSeparatorConfiguration?) -> Bool {
        _forceBridgeFromObjectiveC(o, result: &result); return true
    }
    public static func _unconditionallyBridgeFromObjectiveC(_ o: __UIListSeparatorConfiguration?) -> UIListSeparatorConfiguration {
        o.map { UIListSeparatorConfiguration(_object: $0.copy() as! __UIListSeparatorConfiguration) } ?? UIListSeparatorConfiguration(listAppearance: .plain)
    }
}

// MARK: - UICollectionLayoutListConfiguration
/// a list section's appearance for a compositional layout (UICollectionViewCompositionalLayout.list(using:))
@available(iOS 14.0, *)
public struct UICollectionLayoutListConfiguration {
    // ObjC enums, blocks and options cannot be imported two levels deep into a Swift struct: Apple's nested names as typealiases
    public typealias Appearance = __UICollectionLayoutListConfiguration.Appearance
    public typealias HeaderMode = __UICollectionLayoutListConfiguration.HeaderMode
    public typealias FooterMode = __UICollectionLayoutListConfiguration.FooterMode
    public typealias SwipeActionsConfigurationProvider = __UICollectionLayoutListConfiguration.SwipeActionsConfigurationProvider
    @available(iOS 14.5, *)
    public typealias ItemSeparatorHandler = __UICollectionLayoutListConfiguration.ItemSeparatorHandler
    @available(iOS 26.0, *)
    public typealias ContentHuggingElements = __UICollectionLayoutListConfiguration.ContentHuggingElements
    var _storage: _IsimConfigurationStorage<__UICollectionLayoutListConfiguration>
    init(_object object: __UICollectionLayoutListConfiguration) { _storage = _IsimConfigurationStorage(object) }
    var _o: __UICollectionLayoutListConfiguration { _storage.object }
    mutating func _w() -> __UICollectionLayoutListConfiguration { _isimUnique(&_storage) }

    public init(appearance: Appearance) { _storage = _IsimConfigurationStorage(__UICollectionLayoutListConfiguration(appearance: appearance)) }
    public var appearance: Appearance { _o.appearance }
    public var showsSeparators: Bool { get { _o.showsSeparators } set { _w().showsSeparators = newValue } }
    @available(iOS 14.5, *)
    public var separatorConfiguration: UIListSeparatorConfiguration { get { _o.separatorConfiguration } set { _w().separatorConfiguration = newValue } }
    @available(iOS 14.5, *)
    public var itemSeparatorHandler: ItemSeparatorHandler? { get { _o.itemSeparatorHandler } set { _w().itemSeparatorHandler = newValue } }
    public var backgroundColor: UIColor? { get { _o.backgroundColor } set { _w().backgroundColor = newValue } }
    public var headerMode: HeaderMode { get { _o.headerMode } set { _w().headerMode = newValue } }
    public var footerMode: FooterMode { get { _o.footerMode } set { _w().footerMode = newValue } }
    /// the padding above each section header (nil: the system's)
    @available(iOS 15.0, *)
    public var headerTopPadding: CGFloat? {
        get { _o._isim_hasHeaderTopPadding ? _o.headerTopPadding : nil }
        set { if let p = newValue { _w().headerTopPadding = p } else { _w()._isim_resetHeaderTopPadding() } }
    }
    public var leadingSwipeActionsConfigurationProvider: SwipeActionsConfigurationProvider? {
        get { _o.leadingSwipeActionsConfigurationProvider } set { _w().leadingSwipeActionsConfigurationProvider = newValue }
    }
    public var trailingSwipeActionsConfigurationProvider: SwipeActionsConfigurationProvider? {
        get { _o.trailingSwipeActionsConfigurationProvider } set { _w().trailingSwipeActionsConfigurationProvider = newValue }
    }
    @available(iOS 26.0, *)
    public var contentHuggingElements: ContentHuggingElements { get { _o.contentHuggingElements } set { _w().contentHuggingElements = newValue } }
}
@available(iOS 14.0, *)
extension UICollectionLayoutListConfiguration: _ObjectiveCBridgeable {
    public typealias _ObjectiveCType = __UICollectionLayoutListConfiguration
    public func _bridgeToObjectiveC() -> __UICollectionLayoutListConfiguration { _o.copy() as! __UICollectionLayoutListConfiguration }
    public static func _forceBridgeFromObjectiveC(_ o: __UICollectionLayoutListConfiguration, result: inout UICollectionLayoutListConfiguration?) {
        result = UICollectionLayoutListConfiguration(_object: o.copy() as! __UICollectionLayoutListConfiguration)
    }
    public static func _conditionallyBridgeFromObjectiveC(_ o: __UICollectionLayoutListConfiguration, result: inout UICollectionLayoutListConfiguration?) -> Bool {
        _forceBridgeFromObjectiveC(o, result: &result); return true
    }
    public static func _unconditionallyBridgeFromObjectiveC(_ o: __UICollectionLayoutListConfiguration?) -> UICollectionLayoutListConfiguration {
        o.map { UICollectionLayoutListConfiguration(_object: $0.copy() as! __UICollectionLayoutListConfiguration) } ?? UICollectionLayoutListConfiguration(appearance: .plain)
    }
}

// MARK: - UIContentUnavailableConfiguration (iOS 17)
@available(iOS 17.0, *)
public struct UIContentUnavailableConfiguration: UIContentConfiguration, Hashable, CustomStringConvertible, CustomDebugStringConvertible,
                                                 CustomReflectable {
    public typealias Alignment = __UIContentUnavailableConfiguration.Alignment
    var _storage: _IsimConfigurationStorage<__UIContentUnavailableConfiguration>
    init(_object object: __UIContentUnavailableConfiguration) { _storage = _IsimConfigurationStorage(object) }
    var _o: __UIContentUnavailableConfiguration { _storage.object }
    mutating func _w() -> __UIContentUnavailableConfiguration { _isimUnique(&_storage) }

    public static func empty() -> UIContentUnavailableConfiguration { .init(_object: .empty()) }
    public static func loading() -> UIContentUnavailableConfiguration { .init(_object: .loading()) }
    public static func search() -> UIContentUnavailableConfiguration { .init(_object: .search()) }

    public var image: UIImage? { get { _o.image } set { _w().image = newValue } }
    public var imageProperties: ImageProperties {
        get { ImageProperties(_object: _o.imageProperties.copy() as! __UIContentUnavailableImageProperties) }
        set { _w()._isim_setImageProperties(newValue._o) }
    }
    public var text: String? { get { _o.text } set { _w().text = newValue } }
    public var attributedText: NSAttributedString? { get { _o.attributedText } set { _w().attributedText = newValue } }
    public var textProperties: TextProperties {
        get { TextProperties(_object: _o.textProperties.copy() as! __UIContentUnavailableTextProperties) }
        set { _w()._isim_setTextProperties(newValue._o) }
    }
    public var secondaryText: String? { get { _o.secondaryText } set { _w().secondaryText = newValue } }
    public var secondaryAttributedText: NSAttributedString? { get { _o.secondaryAttributedText } set { _w().secondaryAttributedText = newValue } }
    public var secondaryTextProperties: TextProperties {
        get { TextProperties(_object: _o.secondaryTextProperties.copy() as! __UIContentUnavailableTextProperties) }
        set { _w()._isim_setSecondaryTextProperties(newValue._o) }
    }
    /// the primary button (plain() until set; shown when it has a title, an image or an action)
    public var button: UIButton.Configuration {
        get { UIButton.Configuration(_o: (_o.__button ?? .plain()).copy() as! __UIButtonConfiguration) }
        set { _w().__button = newValue._bridgeToObjectiveC() }
    }
    public var buttonProperties: ButtonProperties {
        get { ButtonProperties(_object: _o.buttonProperties.copy() as! __UIContentUnavailableButtonProperties) }
        set { _w()._isim_setButtonProperties(newValue._o) }
    }
    public var secondaryButton: UIButton.Configuration {
        get { UIButton.Configuration(_o: (_o.__secondaryButton ?? .plain()).copy() as! __UIButtonConfiguration) }
        set { _w().__secondaryButton = newValue._bridgeToObjectiveC() }
    }
    public var secondaryButtonProperties: ButtonProperties {
        get { ButtonProperties(_object: _o.secondaryButtonProperties.copy() as! __UIContentUnavailableButtonProperties) }
        set { _w()._isim_setSecondaryButtonProperties(newValue._o) }
    }
    public var alignment: Alignment { get { _o.alignment } set { _w().alignment = newValue } }
    public var axesPreservingSuperviewLayoutMargins: UIAxis {
        get { _o.axesPreservingSuperviewLayoutMargins } set { _w().axesPreservingSuperviewLayoutMargins = newValue }
    }
    public var directionalLayoutMargins: NSDirectionalEdgeInsets { get { _o.directionalLayoutMargins } set { _w().directionalLayoutMargins = newValue } }
    public var imageToTextPadding: CGFloat { get { _o.imageToTextPadding } set { _w().imageToTextPadding = newValue } }
    public var textToSecondaryTextPadding: CGFloat { get { _o.textToSecondaryTextPadding } set { _w().textToSecondaryTextPadding = newValue } }
    public var textToButtonPadding: CGFloat { get { _o.textToButtonPadding } set { _w().textToButtonPadding = newValue } }
    public var buttonToSecondaryButtonPadding: CGFloat {
        get { _o.buttonToSecondaryButtonPadding } set { _w().buttonToSecondaryButtonPadding = newValue }
    }
    public var background: UIBackgroundConfiguration { get { _o.background } set { _w().background = newValue } }

    @MainActor public func makeContentView() -> UIView & UIContentView { UIContentUnavailableView(configuration: self) }
    /// isim: no state-dependent styling of its own yet; the configuration comes back unchanged
    public func updated(for state: UIConfigurationState) -> UIContentUnavailableConfiguration { self }

    public static func == (a: UIContentUnavailableConfiguration, b: UIContentUnavailableConfiguration) -> Bool {
        a._storage === b._storage || a._o.isEqual(b._o)
    }
    public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
    public var customMirror: Mirror {
        Mirror(self, children: ["text": text as Any, "secondaryText": secondaryText as Any, "image": image as Any, "alignment": alignment,
                                "directionalLayoutMargins": directionalLayoutMargins, "background": background], displayStyle: .struct)
    }
    public var description: String { _isimDescription(customMirror) }
    public var debugDescription: String { description }

    public struct ImageProperties: Hashable, CustomStringConvertible, CustomDebugStringConvertible, CustomReflectable {
        var _storage: _IsimConfigurationStorage<__UIContentUnavailableImageProperties>
        init(_object object: __UIContentUnavailableImageProperties) { _storage = _IsimConfigurationStorage(object) }
        var _o: __UIContentUnavailableImageProperties { _storage.object }
        mutating func _w() -> __UIContentUnavailableImageProperties { _isimUnique(&_storage) }
        public var tintColor: UIColor? { get { _o.tintColor } set { _w().tintColor = newValue } }
        public var preferredSymbolConfiguration: UIImage.SymbolConfiguration? {
            get { _o.preferredSymbolConfiguration } set { _w().preferredSymbolConfiguration = newValue }
        }
        public var cornerRadius: CGFloat { get { _o.cornerRadius } set { _w().cornerRadius = newValue } }
        public var maximumSize: CGSize { get { _o.maximumSize } set { _w().maximumSize = newValue } }
        public var accessibilityIgnoresInvertColors: Bool {
            get { _o.accessibilityIgnoresInvertColors } set { _w().accessibilityIgnoresInvertColors = newValue }
        }
        public static func == (a: ImageProperties, b: ImageProperties) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
        public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
        public var customMirror: Mirror {
            Mirror(self, children: ["tintColor": tintColor as Any, "cornerRadius": cornerRadius, "maximumSize": maximumSize], displayStyle: .struct)
        }
        public var description: String { _isimDescription(customMirror) }
        public var debugDescription: String { description }
    }
    public struct TextProperties: Hashable, CustomStringConvertible, CustomDebugStringConvertible, CustomReflectable {
        var _storage: _IsimConfigurationStorage<__UIContentUnavailableTextProperties>
        init(_object object: __UIContentUnavailableTextProperties) { _storage = _IsimConfigurationStorage(object) }
        var _o: __UIContentUnavailableTextProperties { _storage.object }
        mutating func _w() -> __UIContentUnavailableTextProperties { _isimUnique(&_storage) }
        public var font: UIFont { get { _o.font } set { _w().font = newValue } }
        public var color: UIColor { get { _o.color } set { _w().color = newValue } }
        public var lineBreakMode: NSLineBreakMode { get { _o.lineBreakMode } set { _w().lineBreakMode = newValue } }
        public var numberOfLines: Int { get { _o.numberOfLines } set { _w().numberOfLines = newValue } }
        public var adjustsFontSizeToFitWidth: Bool { get { _o.adjustsFontSizeToFitWidth } set { _w().adjustsFontSizeToFitWidth = newValue } }
        public var minimumScaleFactor: CGFloat { get { _o.minimumScaleFactor } set { _w().minimumScaleFactor = newValue } }
        public var allowsDefaultTighteningForTruncation: Bool {
            get { _o.allowsDefaultTighteningForTruncation } set { _w().allowsDefaultTighteningForTruncation = newValue }
        }
        public static func == (a: TextProperties, b: TextProperties) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
        public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
        public var customMirror: Mirror {
            Mirror(self, children: ["font": font, "color": color, "lineBreakMode": lineBreakMode, "numberOfLines": numberOfLines], displayStyle: .struct)
        }
        public var description: String { _isimDescription(customMirror) }
        public var debugDescription: String { description }
    }
    public struct ButtonProperties: Hashable, CustomStringConvertible, CustomDebugStringConvertible, CustomReflectable {
        var _storage: _IsimConfigurationStorage<__UIContentUnavailableButtonProperties>
        init(_object object: __UIContentUnavailableButtonProperties) { _storage = _IsimConfigurationStorage(object) }
        var _o: __UIContentUnavailableButtonProperties { _storage.object }
        mutating func _w() -> __UIContentUnavailableButtonProperties { _isimUnique(&_storage) }
        public var primaryAction: UIAction? { get { _o.primaryAction } set { _w().primaryAction = newValue } }
        public var menu: UIMenu? { get { _o.menu } set { _w().menu = newValue } }
        public var isEnabled: Bool { get { _o.isEnabled } set { _w().isEnabled = newValue } }
        public var role: UIButton.Role { get { _o.role } set { _w().role = newValue } }
        public static func == (a: ButtonProperties, b: ButtonProperties) -> Bool { a._storage === b._storage || a._o.isEqual(b._o) }
        public func hash(into hasher: inout Hasher) { hasher.combine(_o.hash) }
        public var customMirror: Mirror {
            Mirror(self, children: ["primaryAction": primaryAction as Any, "menu": menu as Any, "isEnabled": isEnabled, "role": role], displayStyle: .struct)
        }
        public var description: String { _isimDescription(customMirror) }
        public var debugDescription: String { description }
    }
}
@available(iOS 17.0, *)
extension UIContentUnavailableConfiguration: _ObjectiveCBridgeable {
    public typealias _ObjectiveCType = __UIContentUnavailableConfiguration
    public func _bridgeToObjectiveC() -> __UIContentUnavailableConfiguration { _o.copy() as! __UIContentUnavailableConfiguration }
    public static func _forceBridgeFromObjectiveC(_ o: __UIContentUnavailableConfiguration, result: inout UIContentUnavailableConfiguration?) {
        result = UIContentUnavailableConfiguration(_object: o.copy() as! __UIContentUnavailableConfiguration)
    }
    public static func _conditionallyBridgeFromObjectiveC(_ o: __UIContentUnavailableConfiguration, result: inout UIContentUnavailableConfiguration?) -> Bool {
        _forceBridgeFromObjectiveC(o, result: &result); return true
    }
    public static func _unconditionallyBridgeFromObjectiveC(_ o: __UIContentUnavailableConfiguration?) -> UIContentUnavailableConfiguration {
        o.map { UIContentUnavailableConfiguration(_object: $0.copy() as! __UIContentUnavailableConfiguration) } ?? .empty()
    }
}

/// the state a view controller's content-unavailable configuration is updated for: its traits and the search text
@available(iOS 17.0, *)
public struct UIContentUnavailableConfigurationState: UIConfigurationState, Hashable {
    public var traitCollection: UITraitCollection
    /// the text of the navigation item's active search controller
    public var searchText: String?
    var _custom: [UIConfigurationStateCustomKey: AnyHashable] = [:]
    public init(traitCollection: UITraitCollection) { self.traitCollection = traitCollection }
    /// an app's own value in the state
    public subscript(key: UIConfigurationStateCustomKey) -> AnyHashable? {
        get { _custom[key] }
        set { _custom[key] = newValue }
    }
}
@available(iOS 17.0, *)
extension UIContentUnavailableConfigurationState: _ObjectiveCBridgeable {
    public typealias _ObjectiveCType = __UIContentUnavailableConfigurationState
    public func _bridgeToObjectiveC() -> __UIContentUnavailableConfigurationState {
        let o = __UIContentUnavailableConfigurationState(traitCollection: traitCollection)
        o.searchText = searchText
        o._isim_custom = Dictionary(uniqueKeysWithValues: _custom.map { ($0.key.rawValue, $0.value.base) })
        return o
    }
    init(_objc o: __UIContentUnavailableConfigurationState) {
        self.init(traitCollection: o.traitCollection)
        searchText = o.searchText
        for (k, v) in o._isim_custom { if let h = v as? AnyHashable { _custom[UIConfigurationStateCustomKey(rawValue: k)] = h } }
    }
    public static func _forceBridgeFromObjectiveC(_ o: __UIContentUnavailableConfigurationState, result: inout UIContentUnavailableConfigurationState?) {
        result = Self(_objc: o)
    }
    public static func _conditionallyBridgeFromObjectiveC(_ o: __UIContentUnavailableConfigurationState, result: inout UIContentUnavailableConfigurationState?) -> Bool {
        result = Self(_objc: o); return true
    }
    public static func _unconditionallyBridgeFromObjectiveC(_ o: __UIContentUnavailableConfigurationState?) -> UIContentUnavailableConfigurationState {
        o.map { Self(_objc: $0) } ?? Self(traitCollection: UITraitCollection.current)
    }
}
@available(iOS 17.0, *)
extension UIViewController {
    /// the configuration shown over the view controller's view while it has no content (nil: none)
    public var contentUnavailableConfiguration: UIContentConfiguration? {
        get { _isimUnbox(__contentUnavailableConfiguration) }
        set { __contentUnavailableConfiguration = _isimBox(newValue) }
    }
}
@available(iOS 17.0, *)
extension UIContentUnavailableView: UIContentView {
    public var configuration: UIContentConfiguration {
        get { __configuration }
        set { if let c = newValue as? UIContentUnavailableConfiguration { __configuration = c } }
    }
    public func supports(_ configuration: UIContentConfiguration) -> Bool { configuration is UIContentUnavailableConfiguration }
}
