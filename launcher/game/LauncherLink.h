#pragma once
// What a game and the launcher say to each other, for any engine that speaks C++17. Copy this file into the game.
// TOGETHER.md explains it, examples.json holds the examples, and tests/test_launcher.py checks this file against them.
// The door itself (who comes in, seats, wrong tries) is written out in together.py. Build it with the engine's own SHA-256 and HMAC.
#include <array>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <map>
#include <random>
#include <string>
#include <vector>

namespace LauncherLink
{
    inline const std::string Letters = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"; // 31, and none that look alike
    inline const char* Mistake = "Something is wrong or missing in that code. Copy it again from your friend.";
    inline const char* Unknown = "That code is for another game.";
    inline const char* Newer = "That code comes from a newer version. Yours has to be updated first.";
    constexpr char Version = 'A';
    constexpr size_t All = 21, Middle = 18, Bytes = 11;

    struct Invite
    {
        char Letter = 0;
        std::array<uint8_t, 4> Address{}; // 0.0.0.0: the host can only be found at home
        uint16_t Port = 0;
        std::array<uint8_t, 5> Secret{};
        std::string Wrong = Mistake; // empty: the code is good
    };

    /// Small letters, spaces and dashes don't matter. This is also the password of a private game.
    inline std::string Tidy(const std::string& Typed)
    {
        std::string Out;
        for (const char One : Typed)
        {
            if (One == ' ' || One == '-' || One == '\t' || One == '\r' || One == '\n') continue;
            Out += One >= 'a' && One <= 'z' ? char(One - 'a' + 'A') : One;
        }
        return Out;
    }

    inline std::string Groups(const std::string& Plain)
    {
        std::string Out;
        for (size_t At = 0; At < Plain.size(); ++At) Out += (At && At % 3 == 0 ? "-" : "") + std::string(1, Plain[At]);
        return Out;
    }

    inline int Check(const std::vector<int>& Digits, size_t Count)
    {
        int Sum = 0;
        for (size_t At = 0; At < Count; ++At) Sum += (int(At) % 30 + 1) * Digits[At];
        return Sum % 31;
    }

    inline std::array<uint8_t, 5> NewSecret()
    {
        std::random_device Source; // the system's own randomness on Windows, Linux and Mac
        std::array<uint8_t, 5> Out{};
        for (uint8_t& One : Out) One = uint8_t(Source());
        return Out;
    }

    inline std::string Write(const Invite& In)
    {
        std::array<uint8_t, Bytes> Held{ In.Address[0], In.Address[1], In.Address[2], In.Address[3], uint8_t(In.Port >> 8), uint8_t(In.Port),
                                         In.Secret[0], In.Secret[1], In.Secret[2], In.Secret[3], In.Secret[4] };
        std::vector<int> Digits(All - 1);
        Digits[0] = int(Letters.find(Version));
        Digits[1] = int(Letters.find(In.Letter));
        for (size_t Digit = Middle; Digit-- > 0;) // one long number, divided by 31 again and again
        {
            int Rest = 0;
            for (uint8_t& One : Held) { const int Now = Rest * 256 + One; One = uint8_t(Now / 31); Rest = Now % 31; }
            Digits[2 + Digit] = Rest;
        }
        Digits.push_back(Check(Digits, All - 1));
        std::string Plain;
        for (const int One : Digits) Plain += Letters[size_t(One)];
        return Groups(Plain);
    }

    inline Invite Read(const std::string& Typed, char Mine)
    {
        Invite Out;
        const std::string Plain = Tidy(Typed);
        std::vector<int> Digits;
        for (const char One : Plain)
        {
            const size_t At = Letters.find(One);
            if (At == std::string::npos) return Out;
            Digits.push_back(int(At));
        }
        if (Digits.size() < 3 || Check(Digits, Digits.size() - 1) != Digits.back()) return Out;
        Out.Letter = Plain[1]; // version, game and check keep their places forever, so an old game can say what is wrong
        if (Plain[1] != Mine) { Out.Wrong = Unknown; return Out; }
        if (Plain[0] != Version) { Out.Wrong = Newer; return Out; }
        if (Plain.size() != All) return Out;
        std::array<uint8_t, Bytes> Held{};
        for (size_t Digit = 0; Digit < Middle; ++Digit)
        {
            int Carry = Digits[2 + Digit];
            for (size_t At = Bytes; At-- > 0;) { const int Now = Held[At] * 31 + Carry; Held[At] = uint8_t(Now); Carry = Now >> 8; }
            if (Carry) return Out; // more than 88 bits
        }
        Out.Port = uint16_t(Held[4] << 8 | Held[5]);
        if (!Out.Port) return Out;
        for (size_t At = 0; At < 4; ++At) Out.Address[At] = Held[At];
        for (size_t At = 0; At < 5; ++At) Out.Secret[At] = Held[6 + At];
        Out.Wrong.clear();
        return Out;
    }

    /// The code the launcher left for this game, once. The file is gone afterwards, and one older than two minutes doesn't count.
    inline std::string Take(const std::filesystem::path& File)
    {
        std::error_code Trouble;
        const auto Written = std::filesystem::last_write_time(File, Trouble);
        if (Trouble) return "";
        const auto Age = std::filesystem::file_time_type::clock::now() - Written;
        std::string Line, Code;
        {
            std::ifstream Stream(File);
            while (std::getline(Stream, Line))
            {
                const size_t Is = Line.find('=');
                if (Is != std::string::npos && Tidy(Line.substr(0, Is)) == "CODE") Code = Tidy(Line.substr(Is + 1));
            }
        }
        std::filesystem::remove(File, Trouble);
        return !Trouble && Age <= std::chrono::minutes(2) && Age >= -std::chrono::seconds(5) ? Code : "";
    }

    /// The answer to "are you open?", or nothing when Asked was something else. No names of players and no addresses in it.
    inline std::string Answer(const std::string& Game, const std::string& Asked, const std::string& Build, int Port, int Players, int Most, bool bLocked, std::string Name)
    {
        const std::string Start = Game + " who is open?|";
        if (Asked.compare(0, Start.size(), Start) != 0) return "";
        const std::string Word = Asked.substr(Start.size());
        if (Word.size() != 8 || Word.find_first_not_of("0123456789ABCDEF") != std::string::npos) return "";
        for (char& One : Name) if (One == '|' || One == '\r' || One == '\n') One = ' ';
        return Game + " open|" + Word + "|" + Game + "|" + std::to_string(Port) + "|" + Build + "|" + (bLocked ? "1" : "0") + "|" + std::to_string(Players) + "||" + Name.substr(0, 60) + "|" + std::to_string(Most);
    }
}
