# Нарезка в телефоне

Движок — **CuraEngine 5.9.0** (Ultimaker, лицензия **AGPL-3.0**), собран под Android arm64 (NDK 27, статический libc++)
и лежит в APK как `lib/arm64-v8a/libcuraengine.so`; приложение запускает его отдельным процессом.

- Исходники движка: https://github.com/Ultimaker/CuraEngine/tree/5.9.0 ; наша сборка без Conan — `engine_build/CMakeLists.txt`
  (fmt/spdlog только заголовки, clipper 6.4.2, заглушки gtest/stb).
- Профили: `profile.py` (машина Creator 5 Pro, материалы) → `pack.py` пересчитывает формулы Cura (`defs/`) во все сочетания
  и пишет `assets/slicer/pack.json`; телефон только складывает готовые куски.
- Проверка на ПК тем же движком под Linux: `test/slice.sh модель.stl [проект.3mf]`.

Условие AGPL: если приложение раздавать другим людям, им нужно дать и исходный код (этот репозиторий + ссылку выше).
