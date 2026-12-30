#include <filesystem>
#include <fstream>
#include <iterator>
#include <vector>
#include <stdexcept>
#include <iostream>
#include <cstring>
#include "../../Franchise/Budgets/Source/RookieCoachManagementScene.h"
#include "../../Franchise/Budgets/Source/RookieSkipScene.h"
#include "../../Playbooks/Source/FullbackFantasyScene.h"
#include "../../Franchise/Edit Player/Source/BreakdownBacking.h"
#include "../../Franchise/Edit Player/Build Output/ReadOnlyNames.inc"

// Offline asset author only. No engine or process APIs.
int wmain(int argc,wchar_t** argv) {
    if(argc!=4) return 1;
    try {
        const std::wstring mode=argv[1];
        std::ifstream in{std::filesystem::path(argv[2]),std::ios::binary};
        if(!in) throw std::runtime_error("Cannot read stock scene");
        std::vector<unsigned char> b((std::istreambuf_iterator<char>(in)),{});
        if(mode==L"breakdown") {
            if(!FullbackUi::HideBreakdownRow(b.data(),b.size()) || !BreakdownBacking::Patch(b.data(),b.size()))
                throw std::runtime_error("Breakdown layout guard");
        } else if(mode==L"coach-management") {
            if(!RookieCoachManagementScene::Patch(b.data(),b.size())) throw std::runtime_error("Coach layout guard");
        } else if(mode==L"fantasy") {
            if(b.size()!=FullbackUi::FantasySize) throw std::runtime_error("Fantasy size");
            b.resize(FullbackUi::FantasyPatchedSize,0);
            if(!FullbackUi::HideFantasySummary(b.data(),b.size())) throw std::runtime_error("Fantasy layout guard");
        } else if(mode==L"skip") {
            if(b.size()!=RookieSkipScene::Size) throw std::runtime_error("Skip size");
            b.resize(RookieSkipScene::PatchedSize,0);
            if(!RookieSkipScene::Patch(b.data(),b.size())) throw std::runtime_error("Skip layout guard");
        } else if(mode==L"sign") {
            if(b.size()!=RookieAutoSignScene::Size) throw std::runtime_error("Signing size");
            b.resize(RookieAutoSignScene::PatchedSize,0);
            if(!RookieAutoSignScene::Patch(b.data(),b.size())) throw std::runtime_error("Signing layout guard");
        } else if(mode==L"franchise-info") {
            // The caller verifies the exact full stock SHA before authoring.
            if(b.size()!=infoSize) throw std::runtime_error("Information size");
            ApplyReadOnlyNames(b.data());
        } else throw std::runtime_error("Unknown scene mode");
        std::ofstream out{std::filesystem::path(argv[3]),std::ios::binary};
        out.write(reinterpret_cast<const char*>(b.data()),b.size());
        out.close();
        if(!out) throw std::runtime_error("Cannot write authored scene");
    } catch(const std::exception& e) { std::cerr<<e.what()<<'\n'; return 2; }
}
