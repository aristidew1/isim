// Bundle self-test (BundleTest.app): localizations and lookups as Core Foundation does them (global resources first, a
// bundle made from a <lang>.lproj folder, plural rules of the table's language, LocalizedStringResource's locale).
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

@main
struct BundleTest {
    static func main() {
        localizationChecks()
        print("bundle test: \(checks - failures)/\(checks) passed")
        exit(Int32(failures))
    }
}
