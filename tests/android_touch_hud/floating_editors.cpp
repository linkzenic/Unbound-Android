#include "ship/window/gui/MobileGuiInput.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>

static bool Frame(const char* editor = nullptr, ImGuiWindowFlags flags = 0, bool collapsed = false) {
    ImGui::NewFrame();
    ImGui::Begin("Main - Deck");
    ImGui::End();
    ImGui::Begin("Main Game");
    ImGui::End();
    ImGui::Begin("GameOverlay", nullptr, ImGuiWindowFlags_NoInputs);
    ImGui::TextUnformatted("HUD notification");
    ImGui::End();
    if (editor) {
        ImGui::SetNextWindowCollapsed(collapsed, ImGuiCond_Always);
        ImGui::Begin(editor, nullptr, flags);
        ImGui::Button("Editable control");
        ImGui::End();
    }
    const bool captured = Ship::HasInteractiveMobileWindow(*ImGui::GetCurrentContext(),
                                                          ImHashStr("Main Game"), ImHashStr("Main - Deck"));
    ImGui::Render();
    return captured;
}

int main() {
    ImGui::CreateContext();
    auto& io = ImGui::GetIO();
    io.IniFilename = nullptr;
    io.LogFilename = nullptr;
    io.DisplaySize = ImVec2(1920, 1080);
    io.DeltaTime = 1.0f / 60.0f;
    unsigned char* pixels;
    int width, height;
    io.Fonts->GetTexDataAsRGBA32(&pixels, &width, &height);

    assert(!Frame());
    assert(!Frame());
    for (const char* name : {"Mods Items Layout", "Save Editor", "Console", "Mod configuration"}) {
        Frame(name);
        assert(Frame(name));
        assert(!Frame()); // Closing the last editor restores controls, without stale WasActive state.
    }
    Frame("Collapsed editor", 0, true);
    assert(Frame("Collapsed editor", 0, true)); // The title bar remains interactive.
    assert(!Frame());
    Frame("Locked tracker", ImGuiWindowFlags_NoInputs);
    assert(!Frame("Locked tracker", ImGuiWindowFlags_NoInputs));
    Frame("Pass-through overlay", ImGuiWindowFlags_NoMouseInputs);
    assert(!Frame("Pass-through overlay", ImGuiWindowFlags_NoMouseInputs));
    Frame("Tooltip", ImGuiWindowFlags_Tooltip | ImGuiWindowFlags_NoTitleBar);
    assert(!Frame("Tooltip", ImGuiWindowFlags_Tooltip | ImGuiWindowFlags_NoTitleBar));
    Frame("Draggable tracker");
    assert(Frame("Draggable tracker"));
    assert(!Frame());
    ImGui::DestroyContext();
    std::puts("PASS: floating editors capture; closing restores; passive HUDs and tooltips do not capture");
}
