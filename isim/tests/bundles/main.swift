// Bundle self-test (BundleTest.app): localizations and lookups as Core Foundation does them (global resources first, a
// bundle made from a <lang>.lproj folder, plural rules of the table's language, LocalizedStringResource's locale), the
// info dictionary's CFBundleNumericVersion, and the app's containers and environment laid out like Apple's Simulator
// (Containers/Bundle/Application/<UUID>/BundleTest.app, Containers/Data/Application/<UUID>, CFFIXED_USER_HOME, TMPDIR).
import Foundation

var failures = 0, checks = 0
func check(_ ok: @autoclosure () -> Bool, _ what: String) {
    checks += 1
    if ok() { print("PASS  \(what)") } else { failures += 1; print("FAIL  \(what)") }
}

let uuid = "[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}"
func matches(_ s: String, _ pattern: String) -> Bool { s.range(of: "^" + pattern + "$", options: .regularExpression) != nil }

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

/// the app's containers and environment, laid out like Apple's Simulator (when it runs on device data)
func containerChecks() {
    let env = ProcessInfo.processInfo.environment
    guard let data = env["ISIM_DATA"] else { print("(no device data: container checks skipped)"); return }
    let home = NSHomeDirectory(), bundle = Bundle.main.bundlePath
    check(matches(home, NSRegularExpression.escapedPattern(for: data) + "/Containers/Data/Application/" + uuid), "data container (\(home))")
    check(matches(bundle, NSRegularExpression.escapedPattern(for: data) + "/Containers/Bundle/Application/" + uuid + "/BundleTest\\.app"),
          "bundle container (\(bundle))")
    check(env["CFFIXED_USER_HOME"] == home, "CFFIXED_USER_HOME is the data container (\(env["CFFIXED_USER_HOME"] ?? "unset"))")
    check(env["TMPDIR"] == home + "/tmp", "TMPDIR is its tmp (\(env["TMPDIR"] ?? "unset"))")
    check(NSTemporaryDirectory() == home + "/tmp/" && FileManager.default.temporaryDirectory.path == home + "/tmp", "NSTemporaryDirectory()")
    check(FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first?.path == home + "/Documents", "Documents")
    func owner(_ dir: String) -> String? {
        (NSDictionary(contentsOfFile: dir + "/.com.apple.mobile_container_manager.metadata.plist") as? [String: Any])?["MCMMetadataIdentifier"] as? String
    }
    check(owner(home) == Bundle.main.bundleIdentifier, "data container metadata names the app")
    check(owner((bundle as NSString).deletingLastPathComponent) == Bundle.main.bundleIdentifier, "bundle container metadata names the app")
    if let file = env["BUNDLETEST_EXPECT_FILE"] {          // (the test put it in the app's isim 0.36 container)
        check(FileManager.default.fileExists(atPath: home + "/" + file), "data of the old layout moved to the container (\(file))")
    }
    print("container data=\(home) bundle=\(bundle)")
    check(env["SIMULATOR_ARCHS"] == "x86_64", "SIMULATOR_ARCHS (\(env["SIMULATOR_ARCHS"] ?? "unset"))")
    check(env["SIMULATOR_LEGACY_ASSET_SUFFIX"] == (env["ISIM_DEVICE"]?.hasPrefix("ipad") == true ? "ipad" : "iphone"),
          "SIMULATOR_LEGACY_ASSET_SUFFIX (\(env["SIMULATOR_LEGACY_ASSET_SUFFIX"] ?? "unset"))")
    let boot = env["SIMULATOR_BOOT_TIME"].flatMap(Double.init) ?? 0, now = Date().timeIntervalSince1970
    check(boot > now - 600 && boot <= now + 1, "SIMULATOR_BOOT_TIME (\(env["SIMULATOR_BOOT_TIME"] ?? "unset"))")
}

@main
struct BundleTest {
    static func main() {
        localizationChecks()
        numericVersionChecks()
        containerChecks()
        print("bundle test: \(checks - failures)/\(checks) passed")
        exit(Int32(failures))
    }
}
