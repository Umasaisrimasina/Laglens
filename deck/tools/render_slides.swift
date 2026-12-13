// Render selected PDF pages to 1920x1080 PNGs.
// usage: swift deck/tools/render_slides.swift deck/LagLens_Round2.pdf video/assets 1,2,3,4,6,8,10
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let a = CommandLine.arguments
guard a.count >= 4, let doc = CGPDFDocument(URL(fileURLWithPath: a[1]) as CFURL) else {
    print("cannot open pdf"); exit(1)
}
let out = a[2]
try? FileManager.default.createDirectory(atPath: out, withIntermediateDirectories: true)
let W = 1920, H = 1080
for tok in a[3].split(separator: ",") {
    guard let n = Int(tok), let page = doc.page(at: n) else { print("no page \(tok)"); continue }
    let box = page.getBoxRect(.mediaBox)
    let cs = CGColorSpaceCreateDeviceRGB()
    let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0,
                        space: cs, bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
    ctx.scaleBy(x: CGFloat(W) / box.width, y: CGFloat(H) / box.height)
    ctx.translateBy(x: -box.minX, y: -box.minY)
    ctx.drawPDFPage(page)
    let img = ctx.makeImage()!
    let name = String(format: "%@/slide%02d.png", out, n)
    let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: name) as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(dest, img, nil)
    CGImageDestinationFinalize(dest)
    print(name, box.width, box.height)
}
