// Straightens photos of paper and reads text with Apple Vision. Local, nothing is uploaded or downloaded.
// Usage: vision IN OUT [IN OUT ...]   One JSON line per image: {"in", "out", "straightened", "text", "unsure"}
import AppKit
import CoreImage
import Foundation
import Vision

let context = CIContext()

func lines(_ image: CGImage, fast: Bool = false) -> [(String, Float)] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = fast ? .fast : .accurate
    request.recognitionLanguages = ["de-DE", "en-US"]
    request.usesLanguageCorrection = !fast
    try? VNImageRequestHandler(cgImage: image, options: [:]).perform([request])
    // Group words into rows first, then read each row from left to right.
    var rows: [[VNRecognizedTextObservation]] = []
    for box in (request.results ?? []).sorted(by: { $0.boundingBox.midY > $1.boundingBox.midY }) {
        if let last = rows.last?.first, abs(last.boundingBox.midY - box.boundingBox.midY) < max(0.006, box.boundingBox.height * 0.4) { rows[rows.count - 1].append(box) } else { rows.append([box]) }
    }
    return rows.map { row in
        let best = row.sorted { $0.boundingBox.minX < $1.boundingBox.minX }.compactMap { $0.topCandidates(1).first }
        return (best.map { $0.string }.joined(separator: "   "), best.map { $0.confidence }.min() ?? 0)
    }
}

func quality(_ image: CGImage) -> Float { lines(image, fast: true).reduce(0) { $0 + $1.1 * Float(min($1.0.count, 60)) } }

func straighten(_ image: CIImage) -> CIImage? {
    let request = VNDetectDocumentSegmentationRequest()
    try? VNImageRequestHandler(ciImage: image, options: [:]).perform([request])
    guard let page = request.results?.first, page.confidence > 0.8 else { return nil }
    let size = image.extent.size, corners = [page.topLeft, page.topRight, page.bottomRight, page.bottomLeft].map { CGPoint(x: $0.x * size.width, y: $0.y * size.height) }
    var area: CGFloat = 0
    for i in 0..<4 { let a = corners[i], b = corners[(i + 1) % 4]; area += a.x * b.y - b.x * a.y }
    let share = abs(area) / 2 / (size.width * size.height)
    guard share > 0.2, share < 0.97 else { return nil }
    // Keep a small margin, a cut-off edge would lose text.
    let cx = corners.map { $0.x }.reduce(0, +) / 4, cy = corners.map { $0.y }.reduce(0, +) / 4
    let wide = corners.map { CIVector(x: min(max(cx + ($0.x - cx) * 1.015, 0), size.width), y: min(max(cy + ($0.y - cy) * 1.015, 0), size.height)) }
    var flat = image.applyingFilter("CIPerspectiveCorrection", parameters: ["inputTopLeft": wide[0], "inputTopRight": wide[1], "inputBottomRight": wide[2], "inputBottomLeft": wide[3]])
    flat = flat.transformed(by: CGAffineTransform(translationX: -flat.extent.minX, y: -flat.extent.minY))
    // Divide by the paper brightness: removes shadows, keeps blue and red ink.
    let radius = Double(max(flat.extent.width, flat.extent.height)) / 90
    let paper = flat.clampedToExtent().applyingFilter("CIMorphologyMaximum", parameters: ["inputRadius": radius]).applyingFilter("CIGaussianBlur", parameters: ["inputRadius": radius]).cropped(to: flat.extent)
    flat = paper.applyingFilter("CIDivideBlendMode", parameters: ["inputBackgroundImage": flat]).cropped(to: flat.extent)
    let long = max(flat.extent.width, flat.extent.height)
    return long < 2000 ? flat.applyingFilter("CILanczosScaleTransform", parameters: ["inputScale": 2000 / long]) : flat
}

let arguments = Array(CommandLine.arguments.dropFirst())
for i in stride(from: 0, to: arguments.count - 1, by: 2) {
    let input = arguments[i], output = arguments[i + 1]
    var answer: [String: Any] = ["in": input, "out": input, "straightened": false, "text": "", "unsure": 0]
    if let image = CIImage(contentsOf: URL(fileURLWithPath: input), options: [.applyOrientationProperty: true]) {
        let turned = (image.properties["Orientation"] as? Int ?? 1) != 1, flat = straighten(image)
        var picture = context.createCGImage(flat ?? image, from: (flat ?? image).extent.integral)
        var changed = turned || flat != nil
        if let upright = picture {
            var read = lines(upright)
            if read.count < 4 || read.map({ $0.1 }).reduce(0, +) / Float(max(read.count, 1)) < 0.35 {  // perhaps sideways or upside down
                var best = quality(upright) * 1.3
                for turn in [CGImagePropertyOrientation.right, .down, .left] {
                    let other = CIImage(cgImage: upright).oriented(turn)
                    if let candidate = context.createCGImage(other, from: other.extent.integral), quality(candidate) > best { best = quality(candidate); picture = candidate; changed = true; read = lines(candidate) }
                }
            }
            answer["text"] = read.map { ($0.1 < 0.5 ? "[unsure] " : "") + $0.0 }.joined(separator: "\n")
            answer["unsure"] = read.filter { $0.1 < 0.5 }.count
            if changed, let picture, let data = NSBitmapImageRep(cgImage: picture).representation(using: .jpeg, properties: [.compressionFactor: 0.92]) {
                try? data.write(to: URL(fileURLWithPath: output)); answer["out"] = output; answer["straightened"] = flat != nil
            }
        }
    }
    if let data = try? JSONSerialization.data(withJSONObject: answer) { print(String(data: data, encoding: .utf8)!) }
}
