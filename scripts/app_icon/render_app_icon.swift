// Render the icon Finder/Dock would show for an app bundle (or any file) to a PNG.
// usage: swift render_app_icon.swift <path> <out.png> [size]
import AppKit

let args = CommandLine.arguments
let size = args.count > 3 ? Double(args[3])! : 512
let icon = NSWorkspace.shared.icon(forFile: args[1])
let canvas = NSImage(size: NSSize(width: size, height: size))
canvas.lockFocus()
icon.draw(in: NSRect(x: 0, y: 0, width: size, height: size))
canvas.unlockFocus()
let rep = NSBitmapImageRep(data: canvas.tiffRepresentation!)!
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: args[2]))
