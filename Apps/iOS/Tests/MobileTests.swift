import XCTest
import CoreLocation
import MetalKit
import WinglightCore
@testable import Winglight

final class MobileTests: XCTestCase {
    func testMobileBundleContainsTheExpandedFleetAndEveryLiveryAtlas() throws {
        // The iOS target uses its own folder references, not the macOS resource bundle.
        let counts: [Aircraft:Int] = [
            .airbus:50, .a20n:2, .a321:2, .a21n:5, .a332:54, .a333:49, .a339:3, .a359:31, .a35k:3,
            .boeing:58, .b38m:3, .b744:2, .b748:3, .b77w:29, .b788:17, .b789:23, .b78x:15, .e190:1
        ]
        XCTAssertEqual(Set(Aircraft.allCases),Set(counts.keys))
        XCTAssertEqual(Livery.catalog.count,counts.values.reduce(0,+))
        XCTAssertEqual(Set(Livery.catalog.map(\.id)).count,Livery.catalog.count)
        for (aircraft,count) in counts {
            let paints=Livery.available(for:aircraft)
            XCTAssertEqual(paints.count,count,aircraft.title)
            XCTAssertEqual(Livery.atlasReference(for:aircraft).asset(for:aircraft),aircraft.defaultAsset,aircraft.title)
            for paint in paints {
                XCTAssertNotNil(paint.textureURL,paint.id)
                if aircraft.usesAtlas {
                    let urls=try XCTUnwrap(paint.atlasURLs,paint.id)
                    XCTAssertTrue((1...16).contains(urls.count),paint.id)
                } else {
                    XCTAssertNotNil(paint.engineURL,paint.id)
                }
            }
        }
    }

    @MainActor func testEveryAircraftRendersWithSharedMetalPipelinesAndReleasesOldResources() async throws {
        let device=try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let solar=SolarController(manager:CLLocationManager(),preferences:UserDefaults(suiteName:"Winglight.MobileTests")!,automatic:false)
        let state=AppState(solar:solar);state.solar.followsClock=false;state.quality = .efficient;state.qaTime=0.015
        let view=OrbitView(frame:CGRect(x:0,y:0,width:390,height:600),device:device)
        view.appState=state;view.colorPixelFormat = .rgba16Float;view.drawableSize=CGSize(width:390,height:600)
        let renderer=Renderer(state:state);renderer.configure(view)
        XCTAssertNil(state.rendererError)
        let d=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.rgba16Float,width:390,height:600,mipmapped:false)
        d.usage=[.renderTarget,.shaderRead]
        let target=try XCTUnwrap(device.makeTexture(descriptor:d))
        let selections=Aircraft.allCases.flatMap { aircraft in
            Dictionary(grouping:Livery.available(for:aircraft),by:{$0.asset(for:aircraft)}).keys.sorted().map { asset in
                (aircraft,Livery.available(for:aircraft).first { $0.asset(for:aircraft)==asset }!)
            }
        }
        let assets=selections.map { aircraft,paint in paint.asset(for:aircraft) }
        XCTAssertEqual(Set(assets),Set(AircraftGeometry.catalog.keys))
        XCTAssertEqual(assets.count,Set(assets).count)
        let originalVariants: Set<String> = [
            "a332-ge","a332-pw","a333-ge","a333-pw",
            "b788-trent","b789-trent","b78x-trent","b789-genx-cxa"
        ]
        let required=originalVariants.union(Aircraft.allCases.map(\.defaultAsset))
        XCTAssertTrue(required.isSubset(of:Set(assets)),"Missing assemblies: \(required.subtracting(assets))")
        let defaults=UserDefaults.standard
        let keys=Aircraft.allCases.map { "livery-"+$0.rawValue }
        let previous=keys.map { defaults.object(forKey:$0) }
        defer {
            for (key,value) in zip(keys,previous) {
                if let value { defaults.set(value,forKey:key) } else { defaults.removeObject(forKey:key) }
            }
        }
        for (aircraft,livery) in selections {
            state.select(aircraft);state.chooseLivery(livery);state.qaTime=0.015;renderer.updateLivery(view)
            let deadline=Date().addingTimeInterval(120)
            while (renderer.loadedAsset != state.assetID || state.liveryLoading) && state.liveryError == nil && Date()<deadline { try await Task.sleep(for:.milliseconds(50)) }
            XCTAssertFalse(state.liveryLoading,"\(aircraft): timed out")
            XCTAssertNil(state.liveryError,"\(aircraft)")
            XCTAssertEqual(renderer.loadedAsset,state.assetID,livery.id)
            XCTAssertEqual(state.settings.geometry?.id,state.assetID,livery.id)
            if aircraft == .b744 || aircraft == .b748 {
                XCTAssertEqual(state.sceneGeometry.engineCenters?.count,4,livery.id)
            }
            if aircraft.usesAtlas {
                // Detect stale legacy-texture routing on the new single-aisle aircraft.
                let slotCount=try XCTUnwrap(livery.atlasURLs,livery.id).count
                XCTAssertGreaterThanOrEqual(renderer.atlasTextures.count,slotCount)
                let fallback=try XCTUnwrap(renderer.fallbackTexture)
                for atlas in renderer.atlasTextures.prefix(slotCount) {
                    XCTAssertFalse(atlas === fallback,livery.id)
                }
            }
            for background in Backdrop.allCases {
                state.backdrop=background;state.weather = .storm;state.updateMotion()
                let command=try XCTUnwrap(renderer.draw(in:view,destination:target),"\(aircraft) / \(background)")
                await command.completed();XCTAssertNil(command.error)
            }
            renderer.releaseInactiveResources()
            XCTAssertEqual(renderer.models.count,1);XCTAssertEqual(renderer.flows.count,1)
        }
    }
    @MainActor func testPortraitProjectionFitsAircraftAndLifecyclePauses() throws {
        let state=AppState(solar:SolarController(manager:CLLocationManager(),preferences:UserDefaults(suiteName:"Winglight.MobileProjection")!,automatic:false))
        let renderer=Renderer(state:state)
        for aircraft in Aircraft.allCases {
            state.select(aircraft);state.flightMotion=false
            for preset in ViewPreset.allCases {
                state.setView(preset)
                let (projection,_,_)=renderer.camera(aspect:390.0/844)
                for point in [SIMD3<Float>(Float(aircraft.span/2),0,0),SIMD3<Float>(Float(-aircraft.span/2),0,0),SIMD3<Float>(0,0,Float(aircraft.length/2)),SIMD3<Float>(0,0,Float(-aircraft.length/2))] {
                    let clip=projection*SIMD4(point,1)
                    XCTAssertLessThan(abs(clip.x/clip.w),1,"\(aircraft) / \(preset)")
                    XCTAssertLessThan(abs(clip.y/clip.w),1,"\(aircraft) / \(preset)")
                }
            }
        }
        let view=OrbitView(frame:CGRect(x:0,y:0,width:390,height:844),device:MTLCreateSystemDefaultDevice())
        view.appState=state;state.togglePlayback();view.scheduleRendering()
        XCTAssertTrue(view.isPaused,"A detached/background scene must stop its display link")
    }
}
