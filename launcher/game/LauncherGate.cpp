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
#include <wincrypt.h>
#include <bcrypt.h>
#pragma comment(lib, "winhttp.lib")
#pragma comment(lib, "crypt32.lib")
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

    /// Who is asked: the owner's server on the internet. Or the one in their private network, when the launcher used that and says where it is.
    struct Door
    {
        wchar_t Host[256] = LAUNCHER_HOST;
        INTERNET_PORT Port = LAUNCHER_PORT;
        DWORD Flags = LAUNCHER_FLAGS;
        bool Private = false;
    };

    /// Anybody can write into this variable, so an address alone counts for nothing. Only the server with the fingerprint in this build is believed.
    inline bool Find(Door& Out)
    {
#if defined(LAUNCHER_PIN)
        wchar_t Told[256] = {};
        const DWORD Length = GetEnvironmentVariableW(LAUNCHER_DOOR, Told, 256);
        SetEnvironmentVariableW(LAUNCHER_DOOR, nullptr);
        if (Length == 0) return true;
        wchar_t* Colon = Length < 256 ? wcschr(Told, L':') : nullptr;
        if (!Colon || Colon == Told || wcsspn(Told, L"abcdefghijklmnopqrstuvwxyz0123456789.-") != size_t(Colon - Told)) return false;
        *Colon = 0;
        wchar_t* End = nullptr;
        const unsigned long Port = wcstoul(Colon + 1, &End, 10);
        if (End == Colon + 1 || *End || Port < 1 || Port > 65535) return false;
        wcscpy_s(Out.Host, Told);
        Out.Port = INTERNET_PORT(Port);
        Out.Flags = WINHTTP_FLAG_SECURE;
        Out.Private = true;
#else
        (void)Out;
#endif
        return true;
    }

#if defined(LAUNCHER_PIN)
    inline bool Known(HINTERNET Request)
    {
        PCCERT_CONTEXT Shown = nullptr;
        DWORD Size = sizeof(Shown), Bytes = 32;
        if (!WinHttpQueryOption(Request, WINHTTP_OPTION_SERVER_CERT_CONTEXT, &Shown, &Size) || !Shown) return false;
        BYTE Hash[32] = {};
        const bool Made = CryptHashCertificate2(BCRYPT_SHA256_ALGORITHM, 0, nullptr, Shown->pbCertEncoded, Shown->cbCertEncoded, Hash, &Bytes) && Bytes == 32;
        CertFreeCertificateContext(Shown);
        wchar_t Words[65] = {};
        for (int At = 0; At < 32; ++At) swprintf_s(Words + At * 2, 3, L"%02x", unsigned(Hash[At]));
        return Made && wcscmp(Words, LAUNCHER_PIN) == 0;
    }

    struct Asked { HINTERNET* Request; bool Right; };

    /// The line is open and nothing was said on it yet. With the wrong server at the other end it is cut here, before it hears the ticket.
    inline void CALLBACK Look(HINTERNET Request, DWORD_PTR Told, DWORD What, LPVOID, DWORD)
    {
        if (What != WINHTTP_CALLBACK_STATUS_SENDING_REQUEST || !Told) return;
        Asked& One = *reinterpret_cast<Asked*>(Told);
        One.Right = Known(Request);
        if (One.Right || !*One.Request) return;
        *One.Request = nullptr;
        WinHttpCloseHandle(Request);
    }
#endif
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

    Door To;
    if (!Find(To)) return false;
    RequestHandle Session(WinHttpOpen(L"Game/1", To.Private ? WINHTTP_ACCESS_TYPE_NO_PROXY : WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,
                                      WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0));
    if (!Session.Handle || !WinHttpSetTimeouts(Session.Handle, 6000, 6000, 8000, 8000)) return false;
    RequestHandle Connection(WinHttpConnect(Session.Handle, To.Host, To.Port, 0));
    if (!Connection.Handle) return false;
    RequestHandle Request(WinHttpOpenRequest(Connection.Handle, L"POST", LAUNCHER_START_PATH, nullptr,
                                             WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, To.Flags));
    DWORD Policy = WINHTTP_OPTION_REDIRECT_POLICY_NEVER;
    if (!Request.Handle || !WinHttpSetOption(Request.Handle, WINHTTP_OPTION_REDIRECT_POLICY, &Policy, sizeof(Policy))) return false;
    DWORD_PTR Told = 0;
#if defined(LAUNCHER_PIN)
    Asked One = {&Request.Handle, false};
    if (To.Private) // nobody else vouches for that server's certificate, so its fingerprint has to be the right one
    {
        DWORD Own = SECURITY_FLAG_IGNORE_UNKNOWN_CA;
        if (!WinHttpSetOption(Request.Handle, WINHTTP_OPTION_SECURITY_FLAGS, &Own, sizeof(Own))
            || WinHttpSetStatusCallback(Request.Handle, Look, WINHTTP_CALLBACK_FLAG_SEND_REQUEST, 0) == WINHTTP_INVALID_STATUS_CALLBACK) return false;
        Told = reinterpret_cast<DWORD_PTR>(&One);
    }
#endif
    if (!WinHttpSendRequest(Request.Handle, Proof.Header, DWORD(-1), WINHTTP_NO_REQUEST_DATA, 0, 0, Told) || !Request.Handle
        || !WinHttpReceiveResponse(Request.Handle, nullptr)) return false;
#if defined(LAUNCHER_PIN)
    if (To.Private && !One.Right) return false;
#endif
    DWORD Status = 0, Bytes = sizeof(Status);
    return WinHttpQueryHeaders(Request.Handle, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                               WINHTTP_HEADER_NAME_BY_INDEX, &Status, &Bytes, WINHTTP_NO_HEADER_INDEX) && Status == 204;
}

#if defined(WITH_ENGINE) && WITH_ENGINE
#include "Windows/HideWindowsPlatformTypes.h"
#endif
#endif
