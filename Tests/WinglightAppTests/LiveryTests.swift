import XCTest
import MetalKit
import WinglightCore
@testable import Winglight

final class LiveryTests: XCTestCase {
    func testCatalogAssetsHaveCorrectResolutionAndCanLoadOnGPU() throws {
        let all=Livery.catalog
        XCTAssertEqual(all.count,372)
        XCTAssertEqual(Set(all.map(\.aircraft)),Set(Aircraft.allCases.map(\.rawValue)))
        XCTAssertEqual(Set(all.map(\.id)).count,all.count)
        XCTAssertEqual(Livery.available(for:.airbus).count,51)
        XCTAssertEqual(Livery.available(for:.boeing).count,59)
        let device=try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let loader=MTKTextureLoader(device:device)
        var loaded=Set<URL>()
        for livery in all {
            try autoreleasepool {
                let url=try XCTUnwrap(livery.textureURL,livery.id)
                let texture=try loader.newTexture(URL:url,options:[.SRGB:true,.generateMipmaps:true,.textureStorageMode:MTLStorageMode.private.rawValue])
                XCTAssertEqual(texture.width,livery.resolution,livery.id)
                XCTAssertEqual(texture.height,livery.textureSize?[1] ?? livery.resolution,livery.id)
                XCTAssertGreaterThan(texture.mipmapLevelCount,1,livery.id)
                let aircraft=try XCTUnwrap(Aircraft(rawValue:livery.aircraft),livery.id)
                XCTAssertNotNil(AircraftGeometry.catalog[livery.asset(for:aircraft)],livery.id)
                if aircraft.usesAtlas {
                    let atlases=try XCTUnwrap(livery.atlasURLs,livery.id)
                    XCTAssertTrue((1...16).contains(atlases.count),livery.id)
                    XCTAssertTrue(atlases.contains(url),livery.id)
                    for atlas in atlases where !loaded.contains(atlas) {
                        let mapped=try loader.newTexture(URL:atlas,options:[.SRGB:true,.generateMipmaps:true,.textureStorageMode:MTLStorageMode.private.rawValue])
                        XCTAssertGreaterThanOrEqual(mapped.width,512,livery.id)
                        XCTAssertGreaterThan(mapped.mipmapLevelCount,1,livery.id)
                        loaded.insert(atlas)
                    }
                }
                if livery.engineTexture != nil {
                    let engine=try loader.newTexture(URL:XCTUnwrap(livery.engineURL),options:[.SRGB:true,.generateMipmaps:true])
                    XCTAssertGreaterThanOrEqual(engine.width,2048,livery.id)
                }
                if aircraft == .e190 && livery.code == "JTA" {
                    XCTAssertEqual(livery.fictional,true,livery.id)
                    XCTAssertTrue(livery.displayTitle.contains("概念") || livery.displayTitle.contains("假想"),livery.id)
                } else {
                    XCTAssertNotEqual(livery.fictional,true,livery.id)
                    XCTAssertFalse(livery.english.localizedCaseInsensitiveContains("fictional"),livery.id)
                }
            }
        }
    }
    func testExpansionPairsResolveToTheirOwnAirframe() throws {
        let requested: [Aircraft:[String]] = [
            .a339:["DAL","CHH","CEB"], .a35k:["CPA","JAL","BAW"], .a359:["KAL"],
            .b38m:["CSN","CXA","UAL"], .b77w:["ANA","JAL","KAL","CSN","CES","CCA","ANZ"],
            .b78x:["KAL"], .b744:["CCA","DLH"], .b748:["CCA","DLH","KAL"],
            .b789:["AAL","AMX","CSH","CSN","QFA","ANZ","WJA"],
            .a21n:["CSN","ANA","APJ","CCA","JST"], .a20n:["ANA","APJ"],
            .a321:["CCA","CSN"], .e190:["JTA"], .a332:["ALK"]
        ]
        var ids=Set<String>()
        for (aircraft,codes) in requested {
            let available=Livery.available(for:aircraft)
            for code in codes {
                let label="\(aircraft.rawValue) / \(code)"
                XCTAssertEqual(available.filter { $0.code == code }.count,1,label)
                let row=try XCTUnwrap(Livery.matching(code,aircraft:aircraft),label)
                XCTAssertTrue(ids.insert(row.id).inserted,label)
                XCTAssertEqual(row.aircraft,aircraft.rawValue,label)
                XCTAssertEqual(Livery.matching(row.id,aircraft:aircraft),row,label)
                XCTAssertTrue(row.asset(for:aircraft).hasPrefix(aircraft.rawValue+"-"),label)
                XCTAssertTrue(row.matches(code.lowercased()),label)
            }
        }
        XCTAssertEqual(ids.count,41)
        XCTAssertEqual(Livery.matching("CCA",aircraft:.b744)?.model,"b744-pw")
        XCTAssertEqual(Livery.matching("DLH",aircraft:.b744)?.model,"b744-cf6")
        XCTAssertNil(Livery.matching("CXA",aircraft:.boeing))
        XCTAssertEqual(Livery.matching("CXA",aircraft:.b38m)?.code,"CXA")
    }
    func testNeutralTextureReferenceMatchesDefaultEngineAssembly() throws {
        for aircraft in Aircraft.allCases where aircraft.usesAtlas {
            let reference=Livery.atlasReference(for:aircraft)
            XCTAssertEqual(reference.aircraft,aircraft.rawValue)
            XCTAssertEqual(reference.asset(for:aircraft),aircraft.defaultAsset)
            XCTAssertFalse(try XCTUnwrap(reference.atlasURLs).isEmpty,reference.id)
        }
    }
    func testAucklandMelbourneFleet() throws {
        let requested: [Aircraft:[String]] = [
            .at76:["ANZ"], .dh8c:["ANZ"], .a388:["QFA","UAE"], .dh8d:["QLK"],
            .sf34:["RXA"], .b763f:["DHL","QFA","FDX","TMN"], .a223:["QLK"],
            .b788:["JST"], .b38m:["VOZ"], .e190:["QLK"], .boeing:["RXA"],
            .a20n:["ANZ"], .a21n:["ANZ"]
        ]
        var ids = Set<String>()
        for (aircraft, codes) in requested {
            for code in codes {
                let row = try XCTUnwrap(Livery.matching(code,aircraft:aircraft))
                XCTAssertEqual(row.aircraft,aircraft.rawValue)
                XCTAssertTrue(ids.insert(row.id).inserted)
                XCTAssertTrue(row.matches(code.lowercased()))
                XCTAssertNotNil(AircraftGeometry.catalog[row.asset(for:aircraft)])
            }
        }
        XCTAssertEqual(ids.count,17)
        XCTAssertEqual(Livery.matching("ANZ",aircraft:.a21n)?.model,"a21n-pw-acf")
        XCTAssertEqual(Livery.matching("VOZ",aircraft:.b38m)?.model,"b38m-leap-voz")
        XCTAssertTrue(try XCTUnwrap(Livery.matching("RXA",aircraft:.boeing)).note.contains("历史"))
        XCTAssertTrue(try XCTUnwrap(Livery.matching("QLK",aircraft:.e190)).matches("澳航支线"))
    }
    func testJapaneseFleetUsesTheRequestedEngineAssemblies() throws {
        for (aircraft, code, model) in [
            (Aircraft.b788,"JAL","b788-genx"), (.b789,"JAL","b789-genx"),
            (.b763,"JAL","b763-cf6"), (.b763,"ANA","b763-cf6"), (.airbus,"SFJ","airbus")
        ] {
            let livery = try XCTUnwrap(Livery.matching(code,aircraft:aircraft))
            XCTAssertEqual(livery.asset(for:aircraft),model)
        }
        XCTAssertNotNil(Livery.matching("SFJ",aircraft:.airbus)?.engineTexture)
    }
    @MainActor func testAirlineSearchSelectionKeepsTheCorrectVariantAndRejectsForeignPaint() throws {
        let defaults=UserDefaults.standard, key="livery-a321"
        let previous=defaults.object(forKey:key)
        defer {
            if let previous { defaults.set(previous,forKey:key) }
            else { defaults.removeObject(forKey:key) }
        }
        let state=AppState()
        let classic=try XCTUnwrap(Livery.matching("CCA",aircraft:.a321))
        let sharklet=try XCTUnwrap(Livery.matching("CSN",aircraft:.a321))
        let neo=try XCTUnwrap(Livery.matching("CSN",aircraft:.a21n))
        state.select(.a321,livery:classic)
        XCTAssertEqual(state.sceneGeometry.span,34.10,accuracy:0.005)
        state.chooseLivery(sharklet)
        XCTAssertEqual(state.sceneGeometry.span,35.80,accuracy:0.005)
        XCTAssertEqual(state.settings.geometry?.id,sharklet.model)
        state.chooseLivery(neo)
        XCTAssertEqual(state.livery,sharklet)
        state.select(.a21n)
        state.select(.a321,livery:neo)
        XCTAssertEqual(state.livery,sharklet)
        XCTAssertEqual(state.sceneGeometry.span,35.80,accuracy:0.005)
        state.chooseLivery(.neutral)
        XCTAssertEqual(state.sceneGeometry.id,Aircraft.a321.defaultAsset)
    }
    func testChineseEnglishAndCodeSearchDoesNotCrossAircraft() {
        XCTAssertTrue(Livery.available(for:.a333).contains { $0.matches("南航") })
        XCTAssertTrue(Livery.available(for:.b789).contains { $0.matches("厦航") })
        XCTAssertTrue(Livery.available(for:.b789).contains { $0.code=="CXA" && $0.special == true })
        XCTAssertTrue(Livery.airChina.matches("国航"))
        XCTAssertTrue(Livery.airChina.matches("中国国际"))
        XCTAssertTrue(Livery.airChina.matches("air china"))
        XCTAssertTrue(Livery.airChina.matches("cca"))
        XCTAssertEqual(Livery.matching("QFA",aircraft:.boeing)?.title,"澳洲航空")
        XCTAssertNil(Livery.matching("QFA",aircraft:.airbus))
        XCTAssertEqual(Livery.matching("CCA",aircraft:.boeing)?.aircraft,"boeing")
    }
    @MainActor func testAircraftRemembersItsOwnLiveryAndNeutralSelection() {
        let defaults=UserDefaults.standard,keys=["livery-airbus","livery-boeing"]
        let before=keys.map { defaults.object(forKey:$0) }
        defer { for (key,value) in zip(keys,before) { if let value { defaults.set(value,forKey:key) } else { defaults.removeObject(forKey:key) } } }
        let state=AppState()
        state.select(.airbus);state.chooseLivery(Livery.matching("EZY",aircraft:.airbus)!)
        state.select(.boeing);state.chooseLivery(Livery.matching("QFA",aircraft:.boeing)!)
        state.select(.airbus);XCTAssertEqual(state.livery.code,"EZY")
        state.select(.boeing);XCTAssertEqual(state.livery.code,"QFA")
        state.chooseLivery(.neutral);state.select(.airbus);state.select(.boeing)
        XCTAssertTrue(state.livery.isNeutral)
    }
}
