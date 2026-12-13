// Caption cards (1920x1080, black on white) and transparent corner labels.
// usage: swift deck/tools/render_cards.swift video/assets
import Foundation
import CoreGraphics
import CoreText
import ImageIO
import UniformTypeIdentifiers

let out = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "video/assets"
try? FileManager.default.createDirectory(atPath: out, withIntermediateDirectories: true)

func draw(_ text: String, w: Int, h: Int, size: CGFloat, bold: Bool, bg: Bool, border: Bool, file: String) {
    let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                        space: CGColorSpaceCreateDeviceRGB(),
                        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    if bg {
        ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
        ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    } else if border {
        ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 0.92))
        ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
        ctx.setStrokeColor(CGColor(red: 0, green: 0, blue: 0, alpha: 1))
        ctx.setLineWidth(3)
        ctx.stroke(CGRect(x: 1.5, y: 1.5, width: CGFloat(w) - 3, height: CGFloat(h) - 3))
    }
    let font = CTFontCreateWithName((bold ? "Helvetica-Bold" : "Helvetica") as CFString, size, nil)
    let attrs: [CFString: Any] = [
        kCTFontAttributeName: font,
        kCTForegroundColorAttributeName: CGColor(red: 0, green: 0, blue: 0, alpha: 1)]
    let line = CTLineCreateWithAttributedString(CFAttributedStringCreate(nil, text as CFString, attrs as CFDictionary))
    let b = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
    ctx.textPosition = CGPoint(x: (CGFloat(w) - b.width) / 2 - b.minX, y: (CGFloat(h) - b.height) / 2 - b.minY)
    CTLineDraw(line, ctx)
    let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: "\(out)/\(file)") as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(dest, ctx.makeImage()!, nil)
    CGImageDestinationFinalize(dest)
    print(file)
}

let cards = [
    "Verdict + Lag Report",
    "Boost: countdown, then it expires on its own",
    "Class correction with confidence",
    "Rollback to safe static CAKE",
    "--reset leaves no trace (NO_TRACE_OK)",
    "Probe level: airtime not available here, so advice"]
for (i, c) in cards.enumerated() {
    draw(c, w: 1920, h: 1080, size: 72, bold: true, bg: true, border: false, file: "card\(i + 1).png")
}
draw("EMULATED lab", w: 360, h: 72, size: 36, bold: true, bg: false, border: true, file: "label_emulated_lab.png")
draw("REAL HOME", w: 300, h: 72, size: 36, bold: true, bg: false, border: true, file: "label_real_home.png")
