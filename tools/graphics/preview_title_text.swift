// Preview actual installed glyph textures and accepted credit textures, without typesetting.
import Foundation
import CoreGraphics
import ImageIO
let args = CommandLine.arguments
precondition(args.count == 3)
let directory = URL(fileURLWithPath: args[1])
let width = 640, height = 280
let context = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
                        space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
context.setFillColor(CGColor(red: 0.035, green: 0.035, blue: 0.045, alpha: 1))
context.fill(CGRect(x: 0, y: 0, width: width, height: height))
func resource(_ name: String, tint: Bool = false) -> CGImage {
    let file = try! Data(contentsOf: directory.appendingPathComponent(name))
    func integer(_ offset: Int) -> Int { Int(file[offset]) | Int(file[offset+1]) << 8 | Int(file[offset+2]) << 16 | Int(file[offset+3]) << 24 }
    let w = integer(68), h = integer(72)
    var rgba = Array(file[92...])
    precondition(rgba.count == w * h * 4)
    if tint {
        for i in stride(from: 0, to: rgba.count, by: 4) { rgba[i+1] = UInt8(Int(rgba[i+1]) * 30 / 255); rgba[i+2] = UInt8(Int(rgba[i+2]) * 30 / 255) }
    }
    let provider = CGDataProvider(data: Data(rgba) as CFData)!
    return CGImage(width: w, height: h, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: w * 4,
                   space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.last.rawValue),
                   provider: provider, decode: nil, shouldInterpolate: true, intent: .defaultIntent)!
}
func draw(_ image: CGImage, x: CGFloat, top: CGFloat, w: CGFloat, h: CGFloat) {
    context.draw(image, in: CGRect(x: x, y: CGFloat(height)-top-h, width: w, height: h))
}
let scale: CGFloat = 4.5
var left: CGFloat = 225
for (i,c) in Array("PRESSSTART").enumerated() {
    draw(resource("oot-glyph-\(c).bin", tint: true), x: 50+(left-195)*scale, top: 50, w: 10*scale, h: 10*scale)
    left += 7
    if i == 4 { left += 5 }
}
draw(resource("gMlTitleText1Tex-accepted.bin"), x: 50+(217.5-195)*scale, top: 50+(184.25-162)*scale, w: 89.5*scale, h: 10.25*scale)
draw(resource("gMlTitleText2Tex-accepted.bin"), x: 50+(217.5-195)*scale, top: 50+(194.5-162)*scale, w: 89.5*scale, h: 9.5*scale)
let destination = CGImageDestinationCreateWithURL(URL(fileURLWithPath: args[2]) as CFURL, "public.png" as CFString, 1, nil)!
CGImageDestinationAddImage(destination, context.makeImage()!, nil)
precondition(CGImageDestinationFinalize(destination))
