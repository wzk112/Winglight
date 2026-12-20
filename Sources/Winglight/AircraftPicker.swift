import SwiftUI
import WinglightCore

struct AircraftPicker: View {
    @ObservedObject var state: AppState
    @State private var search=""
    @FocusState private var searchFocused: Bool

    private struct Choice: Identifiable {
        let aircraft: Aircraft
        let livery: Livery?
        var id: String { aircraft.rawValue + "/" + (livery?.id ?? "") }
        var detail: String { livery?.displayTitle ?? "\(Livery.available(for:aircraft).count) 款涂装" }
    }

    private var choices: [Choice] {
        let query = search.trimmingCharacters(in:.whitespacesAndNewlines)
        let models = Livery.isAirlineCode(query) ? [] : Aircraft.allCases.filter { $0.matches(query) }
        if !models.isEmpty {
            return models.map { Choice(aircraft:$0,livery:nil) }
        }
        // An airline search should open the requested livery and its actual assembly.
        return Aircraft.allCases.flatMap { model in
            Livery.available(for:model).filter { $0.matches(query) }.map { Choice(aircraft:model,livery:$0) }
        }
    }

    var body: some View {
        VStack(alignment:.leading,spacing:18) {
            HStack {
                VStack(alignment:.leading,spacing:5) {
                    Text("机型库").font(.system(size:23,weight:.semibold,design:.rounded))
                    Text("\(Aircraft.allCases.count) 种机型 · \(Livery.catalog.count) 款涂装").font(.system(size:12)).foregroundStyle(.secondary)
                }
                Spacer()
                Button { state.showAircraft=false } label: { Image(systemName:"xmark").frame(width:28,height:28).background(.primary.opacity(0.07),in:Circle()) }.buttonStyle(.plain).accessibilityLabel("关闭机型库")
            }
            HStack {
                Image(systemName:"magnifyingglass")
                TextField("搜索机型、航司或代码",text:$search).textFieldStyle(.plain).focused($searchFocused).submitLabel(.search).onSubmit { searchFocused=false }
                if !search.isEmpty {
                    Button { search="" } label: { Image(systemName:"xmark.circle.fill") }
                        .buttonStyle(.plain).foregroundStyle(.secondary).accessibilityLabel("清除搜索")
                }
            }.padding(12).background(.primary.opacity(0.05),in:RoundedRectangle(cornerRadius:11))
            ScrollView {
                let results = choices
                if results.isEmpty {
                    ContentUnavailableView("没有匹配的机型或航司",systemImage:"magnifyingglass",description:Text("试试 A350、737 MAX 8、厦航或 ANA。"))
                } else {
                    LazyVGrid(columns:[GridItem(.adaptive(minimum:160),spacing:10)],spacing:10) {
                        ForEach(results) { choice in card(choice) }
                    }
                }
            }.scrollDismissesKeyboard(.interactively).panelViewport(height:416)
        }.padding(24).desktopPanel(width:570)
    }

    private func card(_ choice: Choice) -> some View {
        let model = choice.aircraft
        let selected = state.settings.aircraft == model && (choice.livery == nil || choice.livery?.id == state.livery.id)
        let paint = choice.livery ?? (selected ? state.livery : state.preferredLivery(for:model))
        let geometry = AircraftGeometry.catalog[paint.asset(for:model)] ?? model.geometry
        return Button {
            if !selected { state.select(model,livery:choice.livery) }
            state.showAircraft=false
        } label: {
            VStack(alignment:.leading,spacing:10) {
                HStack {
                    Text(model.maker).font(.system(size:9,weight:.semibold)).tracking(1.2)
                    Spacer()
                    if selected { Image(systemName:"checkmark.circle.fill").foregroundStyle(.tint) }
                }.foregroundStyle(.secondary)
                Text(model.modelName).font(.system(size:21,weight:.semibold,design:.rounded)).lineLimit(1).minimumScaleFactor(0.8)
                Text(String(format:"机长 %.2f m · 翼展 %.2f m",geometry.length,geometry.span)).font(.system(size:10)).foregroundStyle(.secondary)
                Text(choice.detail).font(.system(size:11,weight:.medium)).foregroundStyle(.tint)
            }.frame(maxWidth:.infinity,alignment:.leading).padding(15).background(selected ? Color.accentColor.opacity(0.12) : Color.primary.opacity(0.035),in:RoundedRectangle(cornerRadius:14))
        }.buttonStyle(.plain).accessibilityLabel(model.title+"，"+choice.detail).accessibilityAddTraits(selected ? .isSelected : [])
    }
}
