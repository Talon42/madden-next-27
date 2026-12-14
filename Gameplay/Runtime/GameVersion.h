#pragma once

namespace Gameplay {
enum class GameVersion { Unknown, UsPatch6 };
bool IsGameExecutable(const wchar_t* executable);
GameVersion DetectGameVersion(const wchar_t* executable);
}
