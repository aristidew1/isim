"""UIKit's configuration types are Swift structs, as in Apple's SDK (UIListContentConfiguration and its TextProperties /
ImageProperties, UIBackgroundConfiguration, UIShadowProperties, UIListSeparatorConfiguration,
UICollectionLayoutListConfiguration, UIContentUnavailableConfiguration and its property groups, and
UIContentUnavailableConfigurationState): `isim swiftc -typecheck` of
- code that uses them as values (`var`, mutation of nested properties, Hashable, the cells' and views' APIs taking and
  returning them, nonisolated functions as in Apple's SDK) compiles without a diagnostic;
- `let` + mutation, the error a struct gives ("cannot assign to property: 'x' is a 'let' constant"), on each line.
The values' runtime semantics (a copy never changes with the original, a cell keeps its own copy) are checked by
HelloListExtras ("lx values", tests/ui/test_list_extras.py)."""
import os
import re
import subprocess

import pytest
from isimtest import ISIM, ROOT

SDK = ROOT / "out" / "sdk"

VALUES = """import UIKit
func make() -> UIListContentConfiguration {
    var c = UIListContentConfiguration.cell()
    c.text = "x"
    c.textProperties.font = .systemFont(ofSize: 12)
    c.secondaryTextProperties.numberOfLines = 2
    c.imageProperties.tintColor = .red
    c.imageProperties.preferredSymbolConfiguration = UIImage.SymbolConfiguration(scale: .large)
    return c
}
func copies() -> Bool {
    let a = UIListContentConfiguration.subtitleCell()
    var b = a
    b.text = "changed"
    var t = a.textProperties
    t.transform = .uppercase
    return a.text == nil && a.textProperties != t && a == .subtitleCell() && Set([a, .subtitleCell()]).count == 1
}
func background() -> UIBackgroundConfiguration {
    var b = UIBackgroundConfiguration.clear()
    b.cornerRadius = 4
    b.backgroundColorTransformer = .grayscale
    return b.updated(for: UIViewConfigurationState(traitCollection: UITraitCollection()))
}
@available(iOS 18.0, *)
func shadow() -> UIShadowProperties {
    var b = UIBackgroundConfiguration.listCell()
    b.shadowProperties.radius = 2
    return b.shadowProperties
}
@MainActor func cells(_ cell: UITableViewCell, _ list: UICollectionViewListCell) -> String {
    var c = cell.defaultContentConfiguration()
    c.text = "row"
    cell.contentConfiguration = c
    var l: UIListContentConfiguration = list.defaultContentConfiguration()
    l.secondaryText = "detail"
    list.contentConfiguration = l
    cell.backgroundConfiguration = .clear()
    cell.backgroundConfiguration?.cornerRadius = 3
    let view = UIListContentView(configuration: l)
    let content: any UIContentConfiguration = l
    return [(cell.contentConfiguration as? UIListContentConfiguration)?.text, (view.configuration as? UIListContentConfiguration)?.secondaryText,
            "\\(content)"].compactMap { $0 }.joined()
}
@MainActor func lists() -> UICollectionViewLayout {
    var list = UICollectionLayoutListConfiguration(appearance: .insetGrouped)
    list.headerMode = .supplementary
    list.headerTopPadding = nil
    list.separatorConfiguration.color = .red
    list.itemSeparatorHandler = { indexPath, separators in
        var s = separators
        if indexPath.item == 0 { s.topSeparatorVisibility = .hidden }
        s.bottomSeparatorInsets = UIListSeparatorConfiguration.automaticInsets
        return s
    }
    let separators: UIListSeparatorConfiguration = list.separatorConfiguration
    _ = separators == UIListSeparatorConfiguration(listAppearance: .insetGrouped)
    return UICollectionViewCompositionalLayout.list(using: list)
}
final class Inbox: UIViewController {
    override func updateContentUnavailableConfiguration(using state: UIContentUnavailableConfigurationState) {
        var config = UIContentUnavailableConfiguration.search()
        config.text = state.searchText
        config.textProperties.numberOfLines = 2
        config.buttonProperties.role = .destructive
        config.background.backgroundColor = .systemGroupedBackground
        var button = UIButton.Configuration.filled()
        button.title = "Retry"
        config.button = button
        contentUnavailableConfiguration = config
        let shown = contentUnavailableConfiguration as? UIContentUnavailableConfiguration
        _ = shown == config && contentUnavailableConfigurationState.searchText == nil
        _ = UIContentUnavailableView(configuration: config).configuration is UIContentUnavailableConfiguration
    }
}
"""

# each line: a `let` value mutated (an error for a struct; a class would compile)
NOT_VARIABLE = [
    "let a = UIListContentConfiguration.cell(); a.text = \"x\"",
    "let b = UIBackgroundConfiguration.clear(); b.cornerRadius = 1",
    "let t = UIListContentConfiguration.cell().textProperties; t.numberOfLines = 2",
    "let i = UIListContentConfiguration.valueCell().imageProperties; i.cornerRadius = 2",
    "let s = UIBackgroundConfiguration.listCell().shadowProperties; s.opacity = 0.5",
    "let c = UIListContentConfiguration.cell(); c.textProperties.font = .systemFont(ofSize: 9)",
    "let l = UICollectionLayoutListConfiguration(appearance: .plain); l.showsSeparators = false",
    "let p = UIListSeparatorConfiguration(listAppearance: .plain); p.color = .red",
    "let u = UIContentUnavailableConfiguration.empty(); u.text = \"x\"",
    "let bp = UIContentUnavailableConfiguration.empty().buttonProperties; bp.isEnabled = false",
    "let st = UIContentUnavailableConfigurationState(traitCollection: UITraitCollection()); st.searchText = \"q\"",
]


def swiftc(tmp_path, src):
    if subprocess.run([str(ISIM), "toolchain", "which"], capture_output=True).returncode \
            or not (SDK / "usr/lib/swift/UIKit.swiftmodule").is_dir():
        pytest.skip("the Swift toolchain (isim toolchain status) or the Swift overlays are not available")
    f = tmp_path / "values.swift"
    f.write_text(src)
    env = dict(os.environ, ISIM_MIN_IOS="17.0")
    p = subprocess.run([str(ISIM), "swiftc", "-typecheck", str(f)], cwd=tmp_path, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=600)
    return p.returncode, p.stdout


def test_configurations_are_values(tmp_path):
    rc, out = swiftc(tmp_path, VALUES)
    assert rc == 0, out[-4000:]
    assert not re.findall(r"values\.swift:\d+:\d+: (?:warning|error):.*", out), f"no diagnostics, as with Apple's SDK\n{out[-4000:]}"


def test_let_configurations_are_constants(tmp_path):
    head = "import UIKit\n@available(iOS 18.0, *)\nfunc f() {\n"
    first = head.count("\n") + 1
    rc, out = swiftc(tmp_path, head + "\n".join(f"    {code}" for code in NOT_VARIABLE) + "\n}\n")
    assert rc != 0, out[-3000:]
    errors = {}
    for m in re.finditer(r"values\.swift:(\d+):\d+: error: (.*)$", out, re.M):
        errors.setdefault(int(m.group(1)), []).append(m.group(2))
    for i, code in enumerate(NOT_VARIABLE):
        msgs = errors.get(first + i, [])
        assert any(re.search(r"cannot assign to property: '\w+' is a 'let' constant", x) for x in msgs), f"`{code}`: {msgs}\n{out[-3000:]}"
