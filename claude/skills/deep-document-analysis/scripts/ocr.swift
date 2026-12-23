// Texterkennung mit Apple Vision, lokal und ohne Download. Aufruf: ocr BILD [BILD ...]
import Foundation
import Vision
import AppKit
for pfad in CommandLine.arguments.dropFirst() {
    guard let bild = NSImage(contentsOfFile: pfad), let cg = bild.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("FEHLER " + pfad); continue }
    let anfrage = VNRecognizeTextRequest(); anfrage.recognitionLevel = .accurate; anfrage.recognitionLanguages = ["de-DE", "en-US"]; anfrage.usesLanguageCorrection = true
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([anfrage])
    let zeilen = (anfrage.results ?? []).sorted { abs($0.boundingBox.midY - $1.boundingBox.midY) > 0.008 ? $0.boundingBox.midY > $1.boundingBox.midY : $0.boundingBox.minX < $1.boundingBox.minX }
    print("===== " + pfad)
    for z in zeilen { if let t = z.topCandidates(1).first { print((t.confidence < 0.5 ? "[unsicher] " : "") + t.string) } }
}
