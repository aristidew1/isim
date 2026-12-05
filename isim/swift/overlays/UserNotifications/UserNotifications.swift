// isim UserNotifications Swift overlay: DateComponents for calendar triggers (isim's Objective-C framework
// keeps the components as a dictionary because isim's Foundation has no NSDateComponents), and CLRegion for location
// triggers (CLRegion is the CoreLocation overlay's Swift class, so the Objective-C header types it `id` for Swift).
@_exported import UserNotifications
import Foundation
import CoreLocation

extension UNLocationNotificationTrigger {
    public convenience init(region: CLRegion, repeats: Bool) { self.init(__region: region, repeats: repeats) }
    public var region: CLRegion { __region as! CLRegion }
}

extension UNCalendarNotificationTrigger {
    public convenience init(dateMatching dateComponents: DateComponents, repeats: Bool) {
        var v: [String: NSNumber] = [:]
        if let x = dateComponents.era { v["era"] = NSNumber(value: x) }
        if let x = dateComponents.year { v["year"] = NSNumber(value: x) }
        if let x = dateComponents.month { v["month"] = NSNumber(value: x) }
        if let x = dateComponents.day { v["day"] = NSNumber(value: x) }
        if let x = dateComponents.hour { v["hour"] = NSNumber(value: x) }
        if let x = dateComponents.minute { v["minute"] = NSNumber(value: x) }
        if let x = dateComponents.second { v["second"] = NSNumber(value: x) }
        if let x = dateComponents.weekday { v["weekday"] = NSNumber(value: x) }
        self.init(__componentValues: v, repeats: repeats)
    }
    public var dateComponents: DateComponents {
        let v = __componentValues
        var c = DateComponents()
        c.era = v["era"]?.intValue; c.year = v["year"]?.intValue; c.month = v["month"]?.intValue; c.day = v["day"]?.intValue
        c.hour = v["hour"]?.intValue; c.minute = v["minute"]?.intValue; c.second = v["second"]?.intValue; c.weekday = v["weekday"]?.intValue
        return c
    }
}
