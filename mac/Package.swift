// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "SnowGlobe",
    platforms: [.macOS(.v13)],
    targets: [
        .executableTarget(
            name: "SnowGlobe",
            path: "Sources/SnowGlobe"
        )
    ]
)
