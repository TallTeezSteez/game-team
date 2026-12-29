// Asks the owner's server once, before anything opens, whether this start was allowed. Only for locked games. See LauncherGate.h
#if __has_include("LauncherEdition.h")
#include "LauncherEdition.h"
#endif

#if !defined(LAUNCHER_START_PATH)
bool LauncherMayStart() { return true; } // the editor, Test on the owner's own PCs, and games that are open to everybody
#else

#if defined(WITH_ENGINE) && WITH_ENGINE
#include "Windows/WindowsHWrapper.h"
#include "Windows/AllowWindowsPlatformTypes.h"
#else
#include <windows.h>
#endif
#include <shellapi.h>
#include <cwchar>
#include <winhttp.h>
#pragma comment(lib, "winhttp.lib")
#pragma comment(lib, "shell32.lib")

namespace LauncherGateParts
{
    struct RequestHandle
    {
        HINTERNET Handle;
        explicit RequestHandle(HINTERNET In) : Handle(In) {}
        RequestHandle(const RequestHandle&) = delete;
        RequestHandle& operator=(const RequestHandle&) = delete;
        ~RequestHandle() { if (Handle) WinHttpCloseHandle(Handle); }
    };

    struct LaunchProof
    {
        wchar_t Value[65] = {};
        wchar_t Header[256] = {};
        ~LaunchProof() { SecureZeroMemory(this, sizeof(*this)); }
    };

    /// What this start is about to do, by the same words the game itself listens to. The server compares it with what the launcher asked for,
    /// so somebody who may only play alone can't change the start words and host. Two of them at once is nothing the launcher ever does.
    inline const wchar_t* Mode()
    {
        int Count = 0;
        wchar_t** Words = CommandLineToArgvW(GetCommandLineW(), &Count);
        if (!Words) return nullptr;
        const wchar_t* Found = L"solo";
        int Hits = 0;
        for (int At = 1; At < Count; ++At)
        {
            if (_wcsicmp(Words[At], L"-HostPrivate") == 0) { Found = L"host"; ++Hits; }
            else if (_wcsicmp(Words[At], L"-JoinInvite") == 0) { Found = L"invite"; ++Hits; }
            else if (_wcsicmp(Words[At], L"-JoinServer") == 0) { Found = L"server"; ++Hits; }
        }
        LocalFree(Words);
        return Hits > 1 ? nullptr : Found;
    }
}

bool LauncherMayStart()
{
    using namespace LauncherGateParts;
    LaunchProof Proof;
    const DWORD Length = GetEnvironmentVariableW(LAUNCHER_TICKET, Proof.Value, 65);
    SetEnvironmentVariableW(LAUNCHER_TICKET, nullptr);
    if (Length != 64 || wcsspn(Proof.Value, L"0123456789abcdef") != 64) return false;
    const wchar_t* Way = Mode();
    if (!Way || swprintf_s(Proof.Header, L"%ls: %ls\r\n%ls: %ls\r\n", LAUNCHER_HEADER, Proof.Value, LAUNCHER_MODE_HEADER, Way) < 0) return false;

    RequestHandle Session(WinHttpOpen(L"Game/1", WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,
                                      WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0));
    if (!Session.Handle || !WinHttpSetTimeouts(Session.Handle, 6000, 6000, 8000, 8000)) return false;
    RequestHandle Connection(WinHttpConnect(Session.Handle, LAUNCHER_HOST, LAUNCHER_PORT, 0));
    if (!Connection.Handle) return false;
    RequestHandle Request(WinHttpOpenRequest(Connection.Handle, L"POST", LAUNCHER_START_PATH, nullptr,
                                             WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, LAUNCHER_FLAGS));
    DWORD Policy = WINHTTP_OPTION_REDIRECT_POLICY_NEVER;
    if (!Request.Handle || !WinHttpSetOption(Request.Handle, WINHTTP_OPTION_REDIRECT_POLICY, &Policy, sizeof(Policy))) return false;
    if (!WinHttpSendRequest(Request.Handle, Proof.Header, DWORD(-1), WINHTTP_NO_REQUEST_DATA, 0, 0, 0)
        || !WinHttpReceiveResponse(Request.Handle, nullptr)) return false;
    DWORD Status = 0, Bytes = sizeof(Status);
    return WinHttpQueryHeaders(Request.Handle, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                               WINHTTP_HEADER_NAME_BY_INDEX, &Status, &Bytes, WINHTTP_NO_HEADER_INDEX) && Status == 204;
}

#if defined(WITH_ENGINE) && WITH_ENGINE
#include "Windows/HideWindowsPlatformTypes.h"
#endif
#endif
