// Rasterise the glyph list into PS1 4-bit textures. usage: mkfont fontdir glyphs.txt out.bin
import AppKit
let a = CommandLine.arguments
let lines = try! String(contentsOfFile: a[2], encoding: .utf8).components(separatedBy: "\n")
let slots = lines.filter { !$0.isEmpty }          // one code point per line, 0 = empty slot, ^ = small raised, _ = small lowered, =n overbar, a+b accent
let codes = slots.map { Int($0.trimmingCharacters(in: ["^", "_", "="]).components(separatedBy: "+")[0])! }
let accents = slots.map { $0.contains("+") ? Int($0.components(separatedBy: "+")[1])! : 0 }
struct Face { let file: String; let size: CGFloat; let count: Int }
let faces = [Face(file: "OpenSans-Regular.ttf", size: 11.6, count: codes.count),
             Face(file: "OpenSans-Bold.ttf", size: 11.6, count: codes.count),
             Face(file: "OpenSans-Semibold.ttf", size: 18.5, count: 0xD0),
             Face(file: "OpenSans-Light.ttf", size: 38, count: 0x5F)]
let SX: CGFloat = 1.6                               // 512-wide pixels are narrow on a 4:3 screen
var pages: [[UInt8]] = [[UInt8](repeating: 0, count: 65536)]
var px = 1, py = 1, rowH = 0
var table = Data(); var missing = 0
func put<T>(_ v: T) { withUnsafeBytes(of: v) { table.append(contentsOf: $0) } }
func load(_ file: String, _ size: CGFloat) -> CTFont {
  let d = CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath: a[1] + "/" + file) as CFURL) as! [CTFontDescriptor]
  return CTFontCreateWithFontDescriptor(d[0], size, nil)
}
func has(_ f: CTFont, _ c: Int) -> CGGlyph? {
  var g = CGGlyph(0); var ch = Array(String(UnicodeScalar(c)!).utf16)
  return ch.count == 1 && CTFontGetGlyphsForCharacters(f, &ch, &g, 1) ? g : nil
}
for f in faces {
  let big = load(f.file, f.size), smallSize = (f.size * 0.714 * 0.72).rounded() / 0.714      // digits a whole number of pixels high
  let little = load(f.file == "OpenSans-Regular.ttf" ? "OpenSans-Semibold.ttf" : f.file, smallSize)
  let math = load("STIXTwoMath.otf", f.size * 1.12), smallMath = load("STIXTwoMath.otf", smallSize * 1.12)
  for i in 0..<codes.count where i < f.count {
    let kind = slots[i].first!, small = kind == "^" || kind == "_", bar = kind == "="
    var font = small ? little : big
    let lift = kind == "^" ? (f.size * 0.34).rounded() : kind == "_" ? -(f.size * 0.17).rounded() : 0
    var g = CGGlyph(0), ok = bar
    if !bar && codes[i] > 0 {
      if let q = has(font, codes[i]) { g = q; ok = true }
      else if let q = has(math, codes[i]) { g = q; ok = true; font = small ? smallMath : math }
    }
    if !ok { put(UInt32(0)); put(UInt32(0)); missing += codes[i] > 0 ? 1 : 0; continue }
    var adv = CGSize.zero; if !bar { CTFontGetAdvancesForGlyphs(font, .horizontal, &g, &adv, 1) }
    let W = 80, H = 64, OX = 8, OY = 20
    var buf = [UInt8](repeating: 0, count: W * H)
    let ctx = CGContext(data: &buf, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: 0)!
    ctx.setAllowsFontSmoothing(false); ctx.setShouldAntialias(true); ctx.setShouldSubpixelPositionFonts(false)
    ctx.setFillColor(gray: 1, alpha: 1); ctx.translateBy(x: CGFloat(OX), y: CGFloat(OY)); ctx.scaleBy(x: SX, y: 1)
    var p = CGPoint(x: 0, y: lift); 
    if bar { for x in 0..<codes[i] { buf[(H - OY - Int((f.size * 0.92).rounded())) * W + OX + x] = 230 } }
    else { CTFontDrawGlyphs(font, &g, &p, 1, ctx) }
    if accents[i] > 0 {                              // centred over the letter
      let box = CTFontGetBoundingRectsForGlyphs(font, .horizontal, &g, nil, 1), top = max(box.maxY, f.size * 0.5).rounded()
      let c = [0x20D7: 0x2192, 0x302: 0x2C6, 0x303: 0x2DC, 0x307: 0x2D9, 0x308: 0xA8][accents[i]]!
      let af = c == 0x2192 ? load("STIXTwoMath.otf", f.size * 0.62) : big
      var m = has(af, c)!; let mb = CTFontGetBoundingRectsForGlyphs(af, .horizontal, &m, nil, 1)
      var q = CGPoint(x: box.midX - mb.midX, y: top + 1 - mb.minY); CTFontDrawGlyphs(af, &m, &q, 1, ctx)
    }
    ctx.flush()
    var x0 = W, x1 = -1, y0 = H, y1 = -1
    for y in 0..<H { for x in 0..<W where buf[y * W + x] > 12 { x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y) } }
    var w = 0, h = 0
    if x1 >= 0 { w = x1 - x0 + 1; h = y1 - y0 + 1 }
    if px + w + 1 > 256 { px = 1; py += rowH + 1; rowH = 0 }
    if py + h + 1 > 256 { pages.append([UInt8](repeating: 0, count: 65536)); px = 1; py = 1; rowH = 0 }
    if w > 0 { for y in 0..<h { for x in 0..<w {
      let v = CGFloat(buf[(y0 + y) * W + x0 + x]) / 255
      pages[pages.count - 1][(py + y) * 256 + px + x] = UInt8(min(15, (pow(v, 0.8) * 15).rounded())) } } }
    put(UInt8(px)); put(UInt8(py)); put(UInt8(w)); put(UInt8(h))
    put(Int8(w > 0 ? x0 - OX : 0)); put(Int8(w > 0 ? y0 - (H - OY) : 0))   // offsets from pen position / baseline
    put(UInt8((adv.width * SX).rounded())); put(UInt8(pages.count - 1))
    if w > 0 { px += w + 1; rowH = max(rowH, h) }
  }
}
var out = Data(); func w32(_ v: Int) { withUnsafeBytes(of: UInt32(v)) { out.append(contentsOf: $0) } }
w32(pages.count); w32(codes.count); w32(0xD0); w32(0x5F)
out.append(table)
for p in pages { for i in stride(from: 0, to: 65536, by: 2) { out.append(p[i] | p[i + 1] << 4) } }
try! out.write(to: URL(fileURLWithPath: a[3]))
print("\(pages.count) texture pages, \(codes.count) glyph slots, \(missing) missing, \(out.count) bytes")
