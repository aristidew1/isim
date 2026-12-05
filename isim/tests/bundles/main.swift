// Bundle self-test (BundleTest.app): localizations and lookups as Core Foundation does them (global resources first, a
// bundle made from a <lang>.lproj folder, plural rules of the table's language, LocalizedStringResource's locale) and the
// info dictionary's CFBundleNumericVersion.
import Foundation

var failures = 0, checks = 0
func check(_ ok: @autoclosure () -> Bool, _ what: String) {
    checks += 1
    if ok() { print("PASS  \(what)") } else { failures += 1; print("FAIL  \(what)") }
}

func localizationChecks() {
    let main = Bundle.main
    check(main.localizations.sorted() == ["en", "fr"], "localizations: the .lproj folders (\(main.localizations))")
    check(main.preferredLocalizations == ["en"], "preferredLocalizations (\(main.preferredLocalizations))")
    check(main.localizedString(forKey: "greeting", value: nil, table: nil) == "Hello, world!", "main bundle: en string")
    // a bundle made from the app's fr.lproj folder: its tables are global (non-localized) resources there
    let frPath = main.path(forResource: "fr", ofType: "lproj")
    let fr = frPath.flatMap { Bundle(path: $0) }
    check(fr != nil, "Bundle(path: <app>/fr.lproj)")
    let greeting = fr?.localizedString(forKey: "greeting", value: "<missing>", table: nil)
    check(greeting == "Bonjour le monde !", "fr.lproj bundle: Localizable.strings (\(greeting ?? "nil"))")
    let name = fr?.localizedString(forKey: "CFBundleDisplayName", value: "<missing>", table: "InfoPlist")
    check(name == "Paquets", "fr.lproj bundle: InfoPlist.strings (\(name ?? "nil"))")
    check(fr?.localizedString(forKey: "nothing", value: "<missing>", table: nil) == "<missing>", "fr.lproj bundle: a missing key gives the value")
    // its .stringsdict follows French plural rules (0 and 1 are "one"; millions "many")
    let format = fr?.localizedString(forKey: "%lld apples", value: nil, table: nil) ?? "%lld apples"
    let french = Locale(identifier: "fr_FR")
    let zero = String(format: format, locale: french, 0), two = String(format: format, locale: french, 2)
    let million = String(format: format, locale: french, 1_000_000)
    check(zero == "0 pomme" && two == "2 pommes" && million.hasSuffix(" de pommes"),
          "fr.lproj bundle: plural rules of its language (\(zero) / \(two) / \(million))")
    let en = main.localizedString(forKey: "%lld apples", value: nil, table: nil)
    check(String(format: en, locale: Locale(identifier: "en_US"), 0) == "0 apples" && String(format: en, locale: Locale(identifier: "en_US"), 1) == "1 apple",
          "main bundle: English plural rules")
    // LocalizedStringResource resolves in the localization of its locale
    func resource(_ locale: String) -> String {
        String(localized: LocalizedStringResource("greeting", table: nil, locale: Locale(identifier: locale), bundle: .main, comment: nil))
    }
    check(resource("fr_FR") == "Bonjour le monde !", "LocalizedStringResource with a French locale (\(resource("fr_FR")))")
    check(resource("en_US") == "Hello, world!", "LocalizedStringResource with an English locale")
    check(resource("de_DE") == "Hello, world!", "LocalizedStringResource with a locale the app lacks: the preferred localization")
}

/// CFBundleNumericVersion: Core Foundation's encoding of CFBundleVersion, added to every info dictionary
func numericVersionChecks() {
    check(Bundle.main.infoDictionary?["CFBundleNumericVersion"] as? Int == 0x0251_6007, "main bundle: 2.5.1b7 -> 0x02516007")
    let dir = URL(fileURLWithPath: NSTemporaryDirectory()).appendingPathComponent("versions", isDirectory: true)
    try? FileManager.default.removeItem(at: dir)
    let cases: [(String?, Int?)] = [("45", 0x4500_8000), ("1", 0x0100_8000), ("1.2.3", 0x0123_8000), ("3.0d12", 0x0300_200C),
                                     ("1.0a1", 0x0100_4001), (".5", 0x0050_8000), ("100", 0), ("1.2.3.4", 0), ("2.0x", 0), (nil, nil)]
    for (i, (version, expected)) in cases.enumerated() {
        let b = dir.appendingPathComponent("v\(i).bundle", isDirectory: true)
        try? FileManager.default.createDirectory(at: b, withIntermediateDirectories: true)
        var info: [String: Any] = ["CFBundleIdentifier": "dev.kolabs.isim.v\(i)"]
        if let version { info["CFBundleVersion"] = version }
        try? PropertyListSerialization.data(fromPropertyList: info, format: .xml, options: 0).write(to: b.appendingPathComponent("Info.plist"))
        let got = Bundle(path: b.path)?.infoDictionary?["CFBundleNumericVersion"] as? Int
        check(got == expected, "CFBundleVersion \(version ?? "(none)") -> \(expected.map { String($0, radix: 16) } ?? "no key") (\(got.map { String($0, radix: 16) } ?? "no key"))")
    }
}

@main
struct BundleTest {
    static func main() {
        localizationChecks()
        numericVersionChecks()
        print("bundle test: \(checks - failures)/\(checks) passed")
        exit(Int32(failures))
    }
}
