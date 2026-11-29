// Copyright (c) 2026 Electron contributors.
// Use of this source code is governed by the MIT license that can be
// found in the LICENSE file.

#include <windows.h>  // windows.h must be included first
#include <shlobj.h>

#include <algorithm>
#include <array>
#include <memory>

#include "base/base_paths.h"
#include "base/command_line.h"
#include "base/environment.h"
#include "base/files/file_path.h"
#include "base/logging.h"
#include "base/path_service.h"
#include "base/threading/platform_thread.h"
#include "base/win/pe_image.h"
#include "content/public/app/sandbox_helper_win.h"
#include "electron/fuses.h"
#include "sandbox/win/src/sandbox_types.h"

namespace {

void WarmCommonAppDataAfterPreread() {
  // Resolve the same folder used by the GPU cache setup on the existing
  // background reader. Discard the hint's result; its original caller still
  // resolves the path and performs all cache validation and access setup.
  static const HMODULE system_shell32 = []() -> HMODULE {
    std::array<wchar_t, MAX_PATH> path = {};
    const UINT length = ::GetSystemDirectoryW(path.data(), path.size());
    static constexpr auto kSuffix = std::to_array(L"\\shell32.dll");
    if (length == 0 || length + kSuffix.size() > path.size())
      return nullptr;
    for (size_t i = 0; i < kSuffix.size(); ++i)
      path[length + i] = kSuffix[i];
    return ::LoadLibraryExW(path.data(), nullptr, LOAD_LIBRARY_SEARCH_SYSTEM32);
  }();
  if (!system_shell32)
    return;
  using FolderPathFunction = HRESULT(WINAPI*)(HWND, int, HANDLE, DWORD, LPWSTR);
  auto folder = reinterpret_cast<FolderPathFunction>(
      ::GetProcAddress(system_shell32, "SHGetFolderPathW"));
  if (!folder)
    return;
  std::array<wchar_t, MAX_PATH> common_data = {};
  folder(nullptr, CSIDL_COMMON_APPDATA, nullptr, SHGFP_TYPE_CURRENT,
         common_data.data());
}


class RuntimePreReader : public base::PlatformThread::Delegate {
 public:
  RuntimePreReader(HMODULE runtime, SIZE_T size)
      : runtime_(runtime), size_(size) {}

  ~RuntimePreReader() override = default;

  void ThreadMain() override {
    // Node's embedded snapshot and built-in code caches live in .rdata.
    // Read that section before the rest of the image so deserialization can
    // overlap the remaining preread. Cover exactly the same image bytes.
    const base::win::PEImage image(runtime_);
    static constexpr std::array<BYTE, IMAGE_SIZEOF_SHORT_NAME> kDataName = {
        '.', 'r', 'd', 'a', 't', 'a', 0, 0};
    SIZE_T data_offset = 0;
    SIZE_T data_size = 0;
    for (WORD i = 0; i < image.GetNumSections(); ++i) {
      const auto* section = image.GetSectionHeader(i);
      if (std::ranges::equal(section->Name, kDataName) &&
          section->VirtualAddress < size_) {
        data_offset = section->VirtualAddress;
        data_size =
            std::min<SIZE_T>(section->Misc.VirtualSize, size_ - data_offset);
        break;
      }
    }
    if (data_size != 0) {
      ::_WIN32_MEMORY_RANGE_ENTRY data = {image.RVAToAddr(data_offset),
                                          data_size};
      if (::PrefetchVirtualMemory(::GetCurrentProcess(), 1, &data, 0)) {
        std::array<::_WIN32_MEMORY_RANGE_ENTRY, 2> remaining;
        ULONG_PTR count = 0;
        if (data_offset != 0)
          remaining[count++] = {runtime_, data_offset};
        const SIZE_T data_end = data_offset + data_size;
        if (data_end < size_)
          remaining[count++] = {image.RVAToAddr(data_end), size_ - data_end};
        if (count != 0) {
          ::PrefetchVirtualMemory(::GetCurrentProcess(), count,
                                  remaining.data(), 0);
        }
        WarmCommonAppDataAfterPreread();
        delete this;
        return;
      }
    }
    // Unusual images and a failed section preread retain the original hint.
    ::_WIN32_MEMORY_RANGE_ENTRY whole_image = {runtime_, size_};
    ::PrefetchVirtualMemory(::GetCurrentProcess(), 1, &whole_image, 0);
    WarmCommonAppDataAfterPreread();
    delete this;
  }

 private:
  HMODULE runtime_;
  SIZE_T size_;
};

}  // namespace

int APIENTRY wWinMain(HINSTANCE instance, HINSTANCE, wchar_t*, int) {
  base::CommandLine::Init(0, nullptr);

  base::FilePath executable_dir;
  if (!base::PathService::Get(base::DIR_EXE, &executable_dir))
    return ERROR_PATH_NOT_FOUND;
  const base::FilePath runtime_path =
      executable_dir.Append(FILE_PATH_LITERAL("main.dll"));

  sandbox::SandboxInterfaceInfo sandbox_info = {nullptr};
  content::InitializeSandboxInfo(&sandbox_info);

  // Keep the runtime loaded through CRT shutdown, including addon destructors.
  HMODULE runtime = ::LoadLibraryExW(
      runtime_path.value().c_str(), nullptr,
      LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
  if (!runtime) {
    DWORD error = ::GetLastError();
    PLOG(ERROR) << "Unable to load Electron runtime";
    return static_cast<int>(error);
  }

  using MainEntry =
      int (*)(HINSTANCE, sandbox::SandboxInterfaceInfo*, const volatile char*);
  auto main_entry =
      reinterpret_cast<MainEntry>(::GetProcAddress(runtime, "ElectronMain"));
  if (!main_entry) {
    DWORD error = ::GetLastError();
    PLOG(ERROR) << "Unable to find Electron runtime entry point";
    return static_cast<int>(error);
  }

  // Preread the loaded image without mapping a second copy of main.dll. Keep
  // this work off the browser startup thread and below its CPU/I/O priority.
  if (base::CommandLine::ForCurrentProcess()
          ->GetSwitchValueASCII("type")
          .empty() &&
      !base::Environment::Create()->HasVar("ELECTRON_RUN_AS_NODE")) {
    const SIZE_T size =
        base::win::PEImage(runtime).GetNTHeaders()->OptionalHeader.SizeOfImage;
    if (size != 0) {
      std::unique_ptr<RuntimePreReader> reader =
          std::make_unique<RuntimePreReader>(runtime, size);
      if (base::PlatformThread::CreateNonJoinableWithType(
              0, reader.get(), base::ThreadType::kBackground)) {
        reader.release();
      }
    }
  }

  return main_entry(instance, &sandbox_info, electron::fuses::kFuseWire);
}
