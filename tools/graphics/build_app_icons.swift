import Foundation
import CoreGraphics
import ImageIO

let root = URL(fileURLWithPath: CommandLine.arguments[1])
func image(_ path: String) -> CGImage {
    let url = root.appendingPathComponent(path)
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let value = CGImageSourceCreateImageAtIndex(source, 0, nil) else { fatalError("Cannot read \(path)") }
    return value
}
let master = image("soh/branding/Unbound-Icon.png")
let ship = image("soh/branding/Unbound-Ship.png")
let waterSky = image("soh/branding/Unbound-Water-Sky.png")
func render(_ path: String, _ width: Int, _ height: Int, alpha: Bool,
            _ draw: (CGContext, CGRect) -> Void) {
    let info = alpha ? CGImageAlphaInfo.premultipliedLast : CGImageAlphaInfo.noneSkipLast
    let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
        bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: info.rawValue)!
    context.interpolationQuality = .high
    let rect = CGRect(x: 0, y: 0, width: width, height: height)
    draw(context, rect)
    let url = root.appendingPathComponent(path)
    try! FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    let destination = CGImageDestinationCreateWithURL(url as CFURL, "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(destination, context.makeImage()!, nil)
    precondition(CGImageDestinationFinalize(destination))
}
func background(_ c: CGContext, _ rect: CGRect) { c.draw(waterSky, in: rect) }
func foreground(_ c: CGContext, _ rect: CGRect) {
    let side = rect.height * 1.18
    c.draw(ship, in: CGRect(x: (rect.width - side) / 2, y: -rect.height * 0.04, width: side, height: side))
}
for path in ["soh/ios/AppIcon.png", "soh/ios/Assets.xcassets/AppIcon.appiconset/AppIcon.png"] {
    render(path, 1024, 1024, alpha: false) { c, r in c.draw(master, in: r) }
}
let catalog = root.appendingPathComponent("soh/ios/Assets.xcassets/AppIconTV.brandassets")
let files = FileManager.default.enumerator(at: catalog, includingPropertiesForKeys: nil)!
for case let file as URL in files where file.pathExtension == "png" {
    let relative = String(file.path.dropFirst(root.path.count + 1))
    let previous = image(relative)
    if file.lastPathComponent.hasPrefix("Foreground") {
        render(relative, previous.width, previous.height, alpha: true, foreground)
    } else if file.lastPathComponent.hasPrefix("Background") {
        render(relative, previous.width, previous.height, alpha: false, background)
    }
}
for (name, alpha, draw) in [
    ("Background", false, background), ("Foreground", true, foreground)
] {
    render("soh/ios/TVIconSources/AppIconTV-\(name).png", 1280, 768, alpha: alpha, draw)
}
render("soh/ios/TVIconSources/AppIconTV-Composite.png", 1280, 768, alpha: false) { c, r in
    background(c, r); foreground(c, r)
}
let densities = [("mdpi", 1.0), ("hdpi", 1.5), ("xhdpi", 2.0), ("xxhdpi", 3.0), ("xxxhdpi", 4.0)]
for (density, scale) in densities {
    let dir = "Android/app/src/main/res/mipmap-\(density)/"
    let legacy = Int(48 * scale), adaptive = Int(108 * scale)
    render(dir + "ic_launcher.png", legacy, legacy, alpha: false) { c, r in c.draw(master, in: r) }
    render(dir + "ic_launcher_round.png", legacy, legacy, alpha: true) { c, r in
        c.addEllipse(in: r); c.clip(); c.draw(master, in: r)
    }
    render(dir + "ic_launcher_foreground.png", adaptive, adaptive, alpha: true) { c, r in c.draw(ship, in: r) }
    render(dir + "ic_launcher_background.png", adaptive, adaptive, alpha: false) { c, r in
        let sourceWidth = CGFloat(waterSky.width), sourceHeight = CGFloat(waterSky.height)
        let scale = r.height / sourceHeight
        c.draw(waterSky, in: CGRect(x: (r.width - sourceWidth * scale) / 2, y: 0,
                                  width: sourceWidth * scale, height: r.height))
    }
    for name in ["ic_launcher", "ic_launcher_round", "ic_launcher_foreground"] {
        let old = root.appendingPathComponent(dir + name + ".webp")
        if FileManager.default.fileExists(atPath: old.path) { try! FileManager.default.removeItem(at: old) }
    }
}
print("Exported iOS, tvOS layered icons, and Android launcher densities")
