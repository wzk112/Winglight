import XCTest
@testable import WinglightCore

final class AircraftTests: XCTestCase {
    func testAircraftIdentifiersRoundTripWithoutMixingGenerations() {
        for aircraft in Aircraft.allCases {
            for key in [aircraft.rawValue, aircraft.shortName, aircraft.modelName, aircraft.title] {
                XCTAssertEqual(Aircraft.parse(key), aircraft, key)
                XCTAssertTrue(aircraft.matches(key), key)
            }
        }
        let aliases: [(String, Aircraft)] = [
            ("A320", .airbus), ("A320neo", .a20n), ("A321-200", .a321), ("A321neo", .a21n),
            ("A330neo", .a339), ("A350-1000", .a35k), ("737-800", .boeing), ("738", .boeing),
            ("737-8", .b38m), ("7M8", .b38m), ("B737 MAX 8", .b38m), ("747-400", .b744),
            ("747-8i", .b748), ("77W", .b77w), ("ERJ-190", .e190),
            ("ATR72-600", .at76), ("Q300", .dh8c), ("Q400", .dh8d), ("DHC-8-300", .dh8c),
            ("Saab 340", .sf34), ("A220", .a223), ("A380", .a388), ("B767-300F", .b763f)
        ]
        for (key, aircraft) in aliases {
            XCTAssertEqual(Aircraft.parse(key), aircraft, key)
        }
        XCTAssertEqual(Set(Aircraft.allCases.filter { $0.matches("737") }), [.boeing, .b38m])
        XCTAssertEqual(Aircraft.allCases.filter { $0.matches("737-8") }, [.b38m])
        XCTAssertNil(Aircraft.parse("737"))
        XCTAssertNil(Aircraft.parse("747-8F"))
    }

    func testNewSingleAislesUseAtlasesWithoutWidebodyClassification() {
        for aircraft in [Aircraft.a20n, .a21n, .a321, .b38m, .e190] {
            XCTAssertTrue(aircraft.usesAtlas, aircraft.title)
            XCTAssertFalse(aircraft.isWidebody, aircraft.title)
        }
        for aircraft in [Aircraft.airbus, .boeing] {
            XCTAssertFalse(aircraft.usesAtlas, aircraft.title)
            XCTAssertFalse(aircraft.isWidebody, aircraft.title)
        }
        for aircraft in [Aircraft.a339, .a35k, .b744, .b748] {
            XCTAssertTrue(aircraft.usesAtlas, aircraft.title)
            XCTAssertTrue(aircraft.isWidebody, aircraft.title)
        }
    }

    func testFourEngineAircraftHaveTwoMirroredPairsOfDistinctFanAxes() throws {
        let catalog = AircraftGeometry.catalog
        for aircraft in [Aircraft.b744, .b748, .a388] {
            XCTAssertNotNil(catalog[aircraft.defaultAsset], aircraft.title)
        }
        for (id, geometry) in catalog where id.hasPrefix("b744-") || id.hasPrefix("b748-") || id.hasPrefix("a388-") {
            let centers = try XCTUnwrap(geometry.engineCenters, id)
            let fanZ = try XCTUnwrap(geometry.engineZ, id)
            guard centers.count == 4, centers.allSatisfy({ $0.count == 2 && $0.allSatisfy(\.isFinite) }),
                  fanZ.count == centers.count, fanZ.allSatisfy({ abs($0) < geometry.length / 2 }),
                  geometry.engineXY.count == 2 else {
                XCTFail("Invalid engine coordinates for \(id)")
                continue
            }
            // Sort complete stations so a mismatched Z array cannot pass a symmetry check.
            let axes = centers.indices.map { i in
                SIMD3(centers[i][0], centers[i][1], fanZ[i])
            }.sorted { $0.x < $1.x }
            for index in [0, 1] {
                let port = axes[index], starboard = axes[3 - index]
                XCTAssertEqual(port.x, -starboard.x, accuracy: 0.05, id)
                XCTAssertEqual(port.y, starboard.y, accuracy: 0.05, id)
                XCTAssertEqual(port.z, starboard.z, accuracy: 0.05, id)
                XCTAssertGreaterThan(starboard.x, geometry.bodyWidth / 2, id)
                XCTAssertLessThan(starboard.x, geometry.span / 2, id)
            }
            XCTAssertGreaterThan(axes[3].z, axes[2].z, "Outboard fan must sit aft of inboard fan on \(id)")
            // Inboard / outboard stations, measured from the centreline in metres.
            let stations = id.hasPrefix("a388-") ? [13.32,25.77] :
                (id.hasPrefix("b744-") ? [11.68, 21.00] : [11.93, 21.18])
            XCTAssertEqual(axes[2].x, stations[0], accuracy: 0.05, id)
            XCTAssertEqual(axes[3].x, stations[1], accuracy: 0.05, id)
            for component in [0, 1] {
                XCTAssertEqual(geometry.engineXY[component], axes[2][component], accuracy: 0.005, id)
            }
        }
    }
}
