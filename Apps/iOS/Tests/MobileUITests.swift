import XCTest

@MainActor final class MobileUITests: XCTestCase {
    override func setUpWithError() throws { continueAfterFailure=false }
    private func modelButton(_ title: String, in app: XCUIApplication) -> XCUIElement {
        // Cards announce the selected model followed by its livery count or airline.
        app.buttons.matching(NSPredicate(format:"label == %@ OR label BEGINSWITH %@",title,title+"，")).firstMatch
    }
    func testSelectingA350StretchShowsItsOwnAirlines() throws {
        let app=XCUIApplication();app.launchArguments=["--uitesting"];app.launch()
        XCUIDevice.shared.orientation = .portrait
        let picker=app.buttons["选择机型"].firstMatch
        XCTAssertTrue(picker.waitForExistence(timeout:30));picker.tap()
        let modelSearch=app.textFields.firstMatch
        XCTAssertTrue(modelSearch.waitForExistence(timeout:10));modelSearch.tap();modelSearch.typeText("A350\n")
        let stretch=modelButton("Airbus A350-1000",in:app)
        XCTAssertTrue(stretch.waitForExistence(timeout:10))
        XCTAssertTrue(modelButton("Airbus A350-900",in:app).exists)
        stretch.tap()
        let liveries=app.buttons["打开涂装库"].firstMatch
        XCTAssertTrue(liveries.waitForExistence(timeout:10));liveries.tap()
        let search=app.textFields["搜索航空公司或代码"]
        XCTAssertTrue(search.waitForExistence(timeout:10));search.tap();search.typeText("BAW\n")
        let britishAirways=app.buttons.matching(NSPredicate(format:"label CONTAINS %@", "英国航空")).firstMatch
        XCTAssertTrue(britishAirways.waitForExistence(timeout:10))
        let cathay=app.buttons.matching(NSPredicate(format:"label CONTAINS %@", "国泰航空")).firstMatch
        XCTAssertTrue(cathay.waitForNonExistence(timeout:5))
    }

    func testControlsAircraftLiveriesSettingsAndImmersionAcrossOrientations() throws {
        let app=XCUIApplication();app.launchArguments=["--uitesting"];app.launch()
        XCUIDevice.shared.orientation = .landscapeLeft
        XCTAssertTrue(app.buttons["选择机型"].firstMatch.waitForExistence(timeout:30))
        screenshot("landscape")
        app.buttons["选择机型"].firstMatch.tap()
        app.textFields.firstMatch.tap();app.textFields.firstMatch.typeText("A350\n")
        modelButton("Airbus A350-900",in:app).tap()
        XCTAssertTrue(app.buttons["选择机型"].firstMatch.waitForExistence(timeout:10))
        app.buttons["打开涂装库"].firstMatch.tap()
        let search=app.textFields["搜索航空公司或代码"]
        XCTAssertTrue(search.waitForExistence(timeout:10));search.tap();search.typeText("CCA\n")
        app.buttons["素色"].tap()
        screenshot("liveries")
        app.buttons["dismissPanel"].tap()
        if app.buttons["openControls"].exists { app.buttons["openControls"].tap() }
        app.buttons.matching(NSPredicate(format:"label == '设置'")).firstMatch.tap()
        XCTAssertTrue(app.staticTexts["渲染"].waitForExistence(timeout:10))
        app.buttons["灯光"].tap()
        XCTAssertTrue(app.switches["HDR 闪光"].waitForExistence(timeout:10))
        app.buttons["时间与地点"].tap()
        let city=app.buttons["cityMelbourne"]
        for _ in 0..<4 { if city.exists && city.isHittable { break };app.collectionViews.firstMatch.swipeUp() }
        city.tap()
        screenshot("solar-settings")
        app.buttons["dismissPanel"].tap()
        XCUIDevice.shared.orientation = .portrait
        XCTAssertTrue(app.buttons["openControls"].exists || app.scrollViews["tabletSidebar"].exists)
        screenshot("portrait")
        app.buttons["沉浸模式"].tap()
        XCTAssertTrue(app.buttons["退出沉浸模式"].waitForExistence(timeout:5))
        app.buttons["退出沉浸模式"].tap()
        if app.buttons["openControls"].exists { app.buttons["openControls"].tap() }
        XCTAssertTrue(app.switches["按时间计算日照"].waitForExistence(timeout:10))
        screenshot("compact-controls")
        if app.buttons["dismissPanel"].exists { app.buttons["dismissPanel"].tap() }
        XCUIDevice.shared.press(.home);app.activate()
        XCTAssertTrue(app.buttons["openControls"].exists || app.scrollViews["tabletSidebar"].exists)
    }
    private func screenshot(_ name: String) {
        let attachment=XCTAttachment(screenshot:XCUIScreen.main.screenshot())
        attachment.name=name;attachment.lifetime = .keepAlways;add(attachment)
    }
}
