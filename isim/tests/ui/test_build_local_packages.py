"""`isim build` on project layouts of real-world open-source apps (swift-composable-architecture's examples, SwiftUI-Kit):

- Local packages as Xcode opens them: a workspace FileRef to a folder with a Package.swift (its products serve every
  project of the workspace: a product dependency that names no package, like TCA's Todos example), a project file
  reference to a package folder whatever its lastKnownFileType (`folder`), and a local package replacing a remote
  dependency of the same identity (no fetch).
- The manifest SwiftPM picks: Package.swift needs a newer tools version than Swift 6.2's, so Package@swift-5.9.swift
  (version-specific manifest selection) is the one read.
- `package` access: every target of a package gets `-package-name <identity as a C99 identifier>` (manifests of tools
  version 5.9+, unless the target sets packageAccess: false), as SwiftPM passes it (checked against `swift build -v`
  of Swift 6.2.4's SwiftPM); an Xcode target gets it from SWIFT_PACKAGE_NAME (Swift Build).
- Intent definitions: Xcode's generated classes go to DerivedSources/IntentDefinitionGenerated/<definition>/<Class>.swift
  (one file per intent, custom type and enum), so an app file named after the definition (SwiftUI-Kit's
  SwiftUI_Kit_Widget.swift next to SwiftUI_Kit_Widget.intentdefinition) does not collide with them."""
import importlib.util
import json
import plistlib
import re
import subprocess
import types
from pathlib import Path

from isimtest import ISIM, ROOT


def isim(cwd, *args, timeout=900):
    p = subprocess.run([str(ISIM), *map(str, args)], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, errors="replace", timeout=timeout)
    return p.returncode, p.stdout


def write(root, files):
    for rel, text in files.items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def new_app(where, name="App"):
    """an app project as Xcode's template writes it (synchronized folder: files dropped in App/ are its sources)"""
    Path(where).mkdir(parents=True, exist_ok=True)
    rc, log = isim(where, "new", name, "-o", Path(where) / name)
    assert rc == 0, log
    return Path(where) / name


def build_module():
    spec = importlib.util.spec_from_file_location("isim_build_for_test", ROOT / "out/bin/isim-build.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------- local packages of a workspace / project, package access ----------------
def edit_project(pbxproj, objects, product_deps, main_children, package_refs, target_settings):
    """adds objects (OpenStep text) to an `isim new` project and wires them to its app target and main group"""
    text = pbxproj.read_text()
    text = text.replace("\tobjects = {\n", "\tobjects = {\n" + "".join(f"\t\t{o}\n" for o in objects), 1)
    text = text.replace("packageProductDependencies = (\n\t\t\t);",
                        "packageProductDependencies = (\n" + "".join(f"\t\t\t\t{d},\n" for d in product_deps) + "\t\t\t);", 1)
    main = re.search(r"mainGroup = ([0-9A-F]{24})", text).group(1)
    head = re.search(rf"\t\t{main}(?: /\*[^*]*\*/)? = {{\n\t\t\tisa = PBXGroup;\n\t\t\tchildren = \(\n", text)
    text = text[:head.end()] + "".join(f"\t\t\t\t{c},\n" for c in main_children) + text[head.end():]
    text = text.replace("\t\t\tprojectDirPath = \"\";",
                        "\t\t\tpackageReferences = (\n" + "".join(f"\t\t\t\t{r},\n" for r in package_refs) + "\t\t\t);\n"
                        "\t\t\tprojectDirPath = \"\";", 1)
    for k, v in target_settings.items():                 # the app target's configurations (the bundle identifier is theirs)
        text = re.sub(r"(\n(\t+)PRODUCT_BUNDLE_IDENTIFIER = [^;]+;)", rf"\n\2{k} = {v};\1", text)
    pbxproj.write_text(text)


def package(name, products, targets, tools="5.9"):
    prods = ", ".join(f'.library(name: "{p}", targets: ["{p}"])' for p in products)
    return (f"// swift-tools-version: {tools}\nimport PackageDescription\n"
            f'let package = Package(name: "{name}", platforms: [.iOS(.v17)], products: [{prods}], targets: [{targets}])\n')


def test_workspace_local_packages(tmp_path):
    ws = tmp_path / "ws"
    app = new_app(ws)
    write(ws, {
        # Greeter: the workspace's local package (FileRef "group:Greeter"); its Package.swift needs a tools version no
        # Swift has, so SwiftPM reads Package@swift-5.9.swift. Greeter uses GreeterCore's `package` function.
        "Greeter/Package.swift": "// swift-tools-version: 99.0\nimport PackageDescription\n",
        "Greeter/Package@swift-5.9.swift": package("Greeter", ["Greeter"],
            '.target(name: "Greeter", dependencies: ["GreeterCore"]), .target(name: "GreeterCore")'),
        "Greeter/Sources/GreeterCore/Core.swift": 'package func coreWord() -> String { "Hello" }\n',
        "Greeter/Sources/Greeter/Greeter.swift": 'import GreeterCore\npublic func greeting() -> String { coreWord() + ", packages" }\n',
        # Shapes: referenced by the project as a plain folder (lastKnownFileType = folder, like TCA's Todos project)
        "Shapes/Package.swift": package("Shapes", ["Square"], '.target(name: "Square")'),
        "Shapes/Sources/Square/Square.swift": "public func area(side: Int) -> Int { side * side }\n",
        # Clockwork: a local package of the workspace that replaces the remote dependency of the same identity
        "Clockwork/Package.swift": package("Clockwork", ["Clock"], '.target(name: "Clock")'),
        "Clockwork/Sources/Clock/Clock.swift": 'public let tick = "tock"\n',
        "App.xcworkspace/contents.xcworkspacedata": """<?xml version="1.0" encoding="UTF-8"?>
<Workspace
   version = "1.0">
   <FileRef
      location = "group:Greeter">
   </FileRef>
   <FileRef
      location = "group:Clockwork">
   </FileRef>
   <FileRef
      location = "group:App/App.xcodeproj">
   </FileRef>
</Workspace>
""",
        # the app's own `package` declaration builds only with SWIFT_PACKAGE_NAME's -package-name
        "App/App/Uses.swift": "import Greeter\nimport Square\nimport Clock\n"
            "package let appWord = \"app\"\nfunc everything() -> String { \"\\(greeting()) \\(area(side: 3)) \\(tick) \\(appWord)\" }\n",
    })
    ids = {k: f"{0xA11CE000 + i:024X}" for i, k in enumerate(["greeter", "square", "clock", "remote", "shapes"])}
    edit_project(app / "App.xcodeproj/project.pbxproj", [
        f'{ids["greeter"]} /* Greeter */ = {{isa = XCSwiftPackageProductDependency; productName = Greeter; }};',
        f'{ids["square"]} /* Square */ = {{isa = XCSwiftPackageProductDependency; productName = Square; }};',
        f'{ids["clock"]} /* Clock */ = {{isa = XCSwiftPackageProductDependency; package = {ids["remote"]}; productName = Clock; }};',
        f'{ids["remote"]} = {{isa = XCRemoteSwiftPackageReference; repositoryURL = "https://example.invalid/acme/clockwork.git"; '
        f'requirement = {{kind = upToNextMajorVersion; minimumVersion = 1.0.0; }}; }};',
        f'{ids["shapes"]} /* Shapes */ = {{isa = PBXFileReference; lastKnownFileType = folder; name = Shapes; path = ../Shapes; sourceTree = "<group>"; }};',
    ], [ids["greeter"], ids["square"], ids["clock"]], [ids["shapes"]], [ids["remote"]], {"SWIFT_PACKAGE_NAME": "app"})

    rc, log = isim(ws, "build", "-workspace", "App.xcworkspace", "-scheme", "App", "-o", tmp_path / "build")
    assert rc == 0, log[-4000:]
    assert re.search(r"clockwork: the local package \S*/ws/Clockwork replaces https://example\.invalid/acme/clockwork\.git", log), log[-3000:]
    assert "fetching" not in log, "nothing is fetched"
    assert "GreeterCore: package target" in log and "Square: package target" in log, log[-3000:]
    assert (tmp_path / "build/App.app/App").is_file()
    manifests = list((tmp_path / "build/obj/packages").glob("*_Greeter.json"))
    assert len(manifests) == 1 and json.loads(manifests[0].read_text())["toolsVersion"]["_version"] == "5.9.0", \
        "Package@swift-5.9.swift was read"


def test_package_conditions_and_traits(tmp_path):
    """Target dependencies and settings with conditions (platforms, traits), package traits (SE-0450: the default traits
    of a root package, those a dependent asks for, `#if Trait`), and a target's own Swift language mode: a dependency
    only for Linux or for a disabled trait is not built (Broken does not compile), one for an enabled trait is."""
    write(tmp_path, {
        "Host/Package.swift": """// swift-tools-version: 6.1
import PackageDescription
let package = Package(
    name: "Host", platforms: [.iOS(.v17)],
    products: [.library(name: "Host", targets: ["Host"])],
    traits: [.trait(name: "Loud"), .trait(name: "Quiet"), .default(enabledTraits: ["Loud"])],
    dependencies: [.package(path: "../Broken"), .package(path: "../Helper", traits: ["Extra"])],
    targets: [.target(name: "Host", dependencies: [
        .product(name: "Broken", package: "Broken", condition: .when(platforms: [.linux])),
        .product(name: "Broken", package: "Broken", condition: .when(traits: ["Quiet"])),
        .product(name: "Helper", package: "Helper", condition: .when(platforms: [.iOS], traits: ["Loud"])),
    ], swiftSettings: [.define("HOST_LOUD", .when(traits: ["Loud"])), .swiftLanguageMode(.v5)])]
)
""",
        # Swift 5 mode only (a global var is an error in Swift 6); the trait and the trait-conditioned define are set
        "Host/Sources/Host/Host.swift": "import Helper\npublic var counter = 0\n"
            "#if Loud && HOST_LOUD && !Quiet\npublic let volume = extra ? 11 : 0\n#endif\n",
        "Broken/Package.swift": package("Broken", ["Broken"], '.target(name: "Broken")'),
        "Broken/Sources/Broken/Broken.swift": '#error("Broken is only for Linux or the Quiet trait")\n',
        "Helper/Package.swift": """// swift-tools-version: 6.1
import PackageDescription
let package = Package(name: "Helper", platforms: [.iOS(.v17)], products: [.library(name: "Helper", targets: ["Helper"])],
                      traits: [.trait(name: "Extra")], targets: [.target(name: "Helper")])
""",
        "Helper/Sources/Helper/Helper.swift": "#if Extra\npublic let extra = true\n#endif\n",
    })
    rc, log = isim(tmp_path, "build", "-package-path", tmp_path / "Host", "-scheme", "Host", "-o", tmp_path / "build")
    assert rc == 0, log[-4000:]
    assert "Helper: package target" in log and "Broken: package target" not in log, log[-3000:]


def test_package_deployment_target(tmp_path):
    """A package's targets are compiled for the package's own iOS deployment target (Xcode: its `platforms:`), not
    isim's iOS 17 floor: a declaration the package marks obsoleted in iOS 17 (swift-perception's Perception.Bindable)
    is usable inside a package whose minimum is iOS 16."""
    write(tmp_path, {
        "Old/Package.swift": """// swift-tools-version: 5.9
import PackageDescription
let package = Package(name: "Old", platforms: [.iOS(.v16)], products: [.library(name: "Old", targets: ["Old"])],
                      targets: [.target(name: "Old")])
""",
        "Old/Sources/Old/Old.swift": '@available(iOS, introduced: 13, obsoleted: 17, message: "use the new one")\n'
            "public struct Legacy { public init() {} }\npublic func make() -> Any { Legacy() }\n",
    })
    rc, log = isim(tmp_path, "build", "-package-path", tmp_path / "Old", "-scheme", "Old", "-o", tmp_path / "build")
    assert rc == 0, log[-4000:]
    m = build_module()
    assert m.Packages.deployment_target({"platforms": [{"platformName": "ios", "version": "16.0"}]}) == "16.0"
    assert m.Packages.deployment_target({"platforms": [{"platformName": "macos", "version": "13.0"}]}) == "12.2", \
        "no iOS platform: SwiftPM's 12.0, raised to 12.2 (isim has no legacy class layouts)"


def test_package_name_flags(tmp_path):
    m = build_module()
    # what Swift 6.2.4's SwiftPM passes (`swift build -v`): the identity with what C99 identifiers lack replaced by _
    assert m.c99_identifier("swift-composable-architecture") == "swift_composable_architecture"
    assert m.c99_identifier("my-pkg.name") == "my_pkg_name"
    assert m.c99_identifier("42ab.c") == "_2ab_c" and m.c99_identifier("9lives-ünï") == "_lives_ünï"
    pk = m.Packages(types.SimpleNamespace(projects=[], package_cache=[], outdir=str(tmp_path)))
    v = lambda s: {"toolsVersion": {"_version": s}}
    assert pk.package_name_flags("/src/My-Pkg.Name", v("5.9.0"), {"name": "A"}) == ["-package-name", "my_pkg_name"]
    assert pk.package_name_flags("/src/My-Pkg.Name", v("6.1.0"), {"name": "B", "packageAccess": False}) == []
    assert pk.package_name_flags("/src/old", v("5.8.0"), {"name": "C"}) == [], "no package access before tools version 5.9"
    checkout = "/cache/checkouts/xctest-dynamic-overlay@4c27acf5394b"
    pk.remotes["xctest-dynamic-overlay"] = checkout                  # a fetched remote package: its URL's identity
    assert pk.package_name_flags(checkout, v("6.0.0"), {"name": "IssueReporting"}) == ["-package-name", "xctest_dynamic_overlay"]


# ---------------- intent class generation: Xcode's file layout ----------------
def test_intent_classes_named_after_classes(tmp_path):
    app = new_app(tmp_path)
    defn = {
        "INEnums": [{"INEnumName": "Size", "INEnumValues": [
            {"INEnumValueIndex": 0, "INEnumValueName": "unknown"}, {"INEnumValueIndex": 1, "INEnumValueName": "large"}]}],
        "INTypes": [{"INTypeName": "Item", "INTypeProperties": [
            {"INTypePropertyName": "identifier", "INTypePropertyType": "String"},
            {"INTypePropertyName": "displayString", "INTypePropertyType": "String"}]}],
        "INIntents": [{"INIntentName": "Order", "INIntentParameters": [
            {"INIntentParameterName": "item", "INIntentParameterType": "Object", "INIntentParameterObjectType": "Item"},
            {"INIntentParameterName": "size", "INIntentParameterType": "Integer", "INIntentParameterEnumType": "Size"}],
            "INIntentResponse": {"INIntentResponseCodes": [{"INIntentResponseCodeName": "success"}, {"INIntentResponseCodeName": "failure"}]}}],
    }
    (app / "App/Shop.intentdefinition").write_bytes(plistlib.dumps(defn))
    # an app file with the definition's name, as SwiftUI-Kit's widget has (Xcode never names a generated file so)
    (app / "App/Shop.swift").write_text("import Intents\nenum Shop {\n"
                                        "    static func order() -> OrderIntent { let i = OrderIntent(); i.size = .large; return i }\n}\n")
    rc, log = isim(app, "build", "-project", "App.xcodeproj", "-scheme", "App", "-o", tmp_path / "build")
    assert rc == 0, log[-4000:]
    gen = tmp_path / "build/obj/App/DerivedSources/IntentDefinitionGenerated/Shop"
    assert sorted(p.name for p in gen.glob("*.swift")) == ["Item.swift", "OrderIntent.swift", "Size.swift"]
    assert "public class OrderIntentResponse: INIntentResponse" in (gen / "OrderIntent.swift").read_text()
    assert (tmp_path / "build/App.app/Shop.intentdefinition").is_file()
