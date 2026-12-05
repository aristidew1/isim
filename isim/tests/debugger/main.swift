// A program debugged by test_debugger.py: it stops at the lines marked "break:" and reads the variables there.
struct Point {
    var x: Int
    var y: Int
}

final class Counter {
    var count = 0
    let name: String
    init(name: String) { self.name = name }
    func bump(by step: Int) -> Int {
        let before = count
        count += step                                   // break: bump
        return before
    }
}

func compute(_ values: [Int]) -> Int {
    var total = 0
    for v in values {
        total += Int(helper_scale(Int32(v), 2))         // break: loop
    }
    let p = Point(x: total, y: values.count)
    print("point", p.x, p.y)
    return total
}

let counter = Counter(name: "clicks")
let result = compute([1, 2, 3, 4])
let before = counter.bump(by: result)
print("result", result, before, counter.count)
