// Decode existing artwork for a texture resource; preserve all source pixels and aspect ratio.
import Foundation
import CoreGraphics
import ImageIO

let args = CommandLine.arguments
if args.count != 3 { fatalError("Usage: decode_ui_logo.swift source.png output.rgba") }
let url = URL(fileURLWithPath: args[1])
guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
      let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { fatalError("Cannot decode logo") }
let width = image.width, height = image.height
precondition(width >= height && width <= 4096)
var pixels = [UInt8](repeating: 0, count: width * height * 4)
pixels.withUnsafeMutableBytes { buffer in
    let context = CGContext(data: buffer.baseAddress, width: width, height: height, bitsPerComponent: 8,
                            bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue)!
    context.interpolationQuality = .none
    context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
}
// The renderer uses straight alpha; undo CoreGraphics' premultiplication.
for i in stride(from: 0, to: pixels.count, by: 4) {
    let alpha = Int(pixels[i + 3])
    if alpha > 0 && alpha < 255 {
        for channel in 0..<3 { pixels[i + channel] = UInt8(min(255, (Int(pixels[i + channel]) * 255 + alpha / 2) / alpha)) }
    }
}
try Data(pixels).write(to: URL(fileURLWithPath: args[2]), options: .atomic)
print("Decoded \(width)x\(height) RGBA artwork without resampling")
