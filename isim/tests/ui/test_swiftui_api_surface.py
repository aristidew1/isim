"""SwiftUI / SwiftData API surface that real-world apps use (clean-architecture-swiftui's Countries app), in Apple's
shapes: SwiftData's `Query<Element, Result>` (two generic parameters, initializers with `animation:` or
`transaction:`), `EnvironmentalModifier` (resolved with the modified view's environment), the iOS 13
`Section(header:content:)` family, and NavigationView's styles (`navigationViewStyle(_:)`, `StackNavigationViewStyle`,
...; deprecated on Apple but still available). The source type-checks against isim's SDK, and an app using them runs:
the modifier resolves with the environment's locale, the query's models reach the view through `Query<Note, [Note]>`."""
import subprocess

import pytest
from isimtest import ISIM, ROOT

SDK = ROOT / "out/sdk"

SOURCE = r'''
import SwiftUI
import SwiftData

@Model final class Note {
    var title: String
    init(title: String) { self.title = title }
}

/// Apple's EnvironmentalModifier: no body, resolve(in:) gives the modifier to apply
struct LocaleTag: EnvironmentalModifier {
    final class Seen { var locale = "" }
    let seen: Seen
    func resolve(in environment: EnvironmentValues) -> some ViewModifier {
        seen.locale = environment.locale.identifier
        print("api-surface: resolved in \(environment.locale.identifier)")
        return Tag(name: environment.locale.identifier)
    }
    struct Tag: ViewModifier {
        let name: String
        func body(content: Content) -> some View {
            let _ = print("api-surface: applied tag \(name)")
            content.accessibilityIdentifier("tag-\(name)")
        }
    }
}

/// a view that gets its query from outside (Countries' QueryView)
struct NotesView: View {
    @Query var notes: [Note]
    init(query: Query<Note, [Note]>) { _notes = query }
    var body: some View {
        ForEach(notes) { Text($0.title) }
            .onAppear { print("api-surface: notes \(notes.map(\.title).joined(separator: ","))") }
    }
}

func builders(_ text: String) -> Query<Note, [Note]> {
    Query(filter: #Predicate<Note> { $0.title.contains(text) }, sort: \Note.title, order: .reverse, animation: .default)
}

struct Shapes: View {
    @Query var all: [Note]
    @Query(sort: \Note.title, animation: .easeIn) var sorted: [Note]
    @Query(FetchDescriptor<Note>(), transaction: Transaction(animation: nil)) var described: [Note]
    @Query(filter: #Predicate<Note> { !$0.title.isEmpty }, sort: [SortDescriptor(\Note.title)], transaction: Transaction()) var filtered: [Note]
    var body: some View {
        List {
            Section(header: Text("Header")) { Text("a") }
            Section(footer: Text("Footer")) { Text("b") }
            Section(header: Text("H"), footer: Text("F")) { Text("c") }
        }
        .navigationViewStyle(.stack)
        .navigationViewStyle(StackNavigationViewStyle())
        .navigationViewStyle(DoubleColumnNavigationViewStyle())
        .navigationViewStyle(DefaultNavigationViewStyle())
        .navigationViewStyle(.automatic)
        .navigationViewStyle(.columns)
        .modifier(LocaleTag(seen: .init()))
    }
}

/// iOS 13's Slider forms (label last, value labels as values), a format specifier in a localized string, `.spring()`
struct Controls: View {
    @State var volume = 50.0
    var body: some View {
        VStack {
            Slider(value: $volume, in: 0...100, minimumValueLabel: Text("0%"), maximumValueLabel: Text("100%"), label: { Text("Volume") })
            Slider(value: $volume, in: 0...100, step: 1, minimumValueLabel: Text("0"), maximumValueLabel: Text("100"), label: { Text("Step") })
            Slider(value: $volume, in: 0...100, onEditingChanged: { _ in }, label: { Text("Plain") })
            Slider(value: $volume, in: 0...100, step: 5, label: { Text("Stepped") }, minimumValueLabel: { Text("min") }, maximumValueLabel: { Text("max") })
            Text("Volume: \(volume, specifier: "%.1f") dB")
        }
    }
}
func describe(_ a: Animation) -> String {
    switch a {
    case .spring(): return "spring"
    default: return "other"
    }
}
'''

APP = r'''
import SwiftUI
import SwiftData

@main
struct AppMain: App {
    var body: some Scene {
        WindowGroup {
            NavigationView {
                List {
                    Section(header: Text("Notes")) {
                        NotesView(query: Query(sort: \Note.title, animation: .default))
                    }
                    Text("Scale: \(0.5 * 100, specifier: "%.0f")%")
                }
                Text("Select a note")                  // the initial detail column: not shown in a compact width
            }
            .navigationViewStyle(StackNavigationViewStyle())
            .modifier(LocaleTag(seen: .init()))
            .environment(\.locale, Locale(identifier: "fr_FR"))
            .modelContainer(Seed.container)
        }
    }
}

@MainActor enum Seed {
    static let container: ModelContainer = {
        let c = try! ModelContainer(for: Note.self, configurations: ModelConfiguration(isStoredInMemoryOnly: true))
        for t in ["pear", "apple", "fig"] { c.mainContext.insert(Note(title: t)) }
        try! c.mainContext.save()
        return c
    }()
}
'''


def test_api_surface_typechecks(tmp_path):
    if subprocess.run([str(ISIM), "toolchain", "which"], capture_output=True).returncode \
            or not (SDK / "usr/lib/swift/SwiftUI.swiftmodule").is_dir():
        pytest.skip("the Swift toolchain (isim toolchain status) or the Swift overlays are not available")
    f = tmp_path / "surface.swift"
    f.write_text(SOURCE)
    p = subprocess.run([str(ISIM), "swiftc", "-typecheck", "-parse-as-library", str(f)], cwd=tmp_path,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    assert p.returncode == 0, p.stdout[-4000:]
    assert "warning" not in p.stdout, p.stdout[-4000:]


def test_api_surface_runs(tmp_path, launch):
    rc = subprocess.run([str(ISIM), "new", "Surface", "-o", str(tmp_path / "Surface")], capture_output=True, text=True)
    assert rc.returncode == 0, rc.stdout + rc.stderr
    src = tmp_path / "Surface/Surface"
    for f in src.glob("*.swift"):
        f.unlink()                                         # the template's App and ContentView
    (src / "Surface.swift").write_text(SOURCE)
    (src / "AppMain.swift").write_text(APP)
    p = subprocess.run([str(ISIM), "build", "-project", "Surface.xcodeproj", "-scheme", "Surface", "-o", str(tmp_path / "build")],
                       cwd=tmp_path / "Surface", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900)
    assert p.returncode == 0, p.stdout[-4000:]
    app = launch(tmp_path / "build/Surface.app")
    app.wait_log(r"^api-surface: resolved in fr_FR$")
    app.wait_log(r"^api-surface: applied tag fr_FR$")              # the resolved modifier is the one applied
    app.wait_log(r"^api-surface: notes apple,fig,pear$")
    app.wait_view(r"text=Scale: 50%")                               # the specifier formats the value
    app.wait_view(r"text=Select a note", gone=True)                 # NavigationView on iPhone: the first column only
    app.quit()
