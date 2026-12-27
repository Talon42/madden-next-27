#pragma once
#include <cstdint>
#include <cstddef>
namespace LeagueRecordHistory {
enum class Scope:int {Season=0,Game=1};
enum class ReadStatus:int {Valid,Missing,Failed};
struct Row {Scope scope;int psix;int scaledValue;int year;const char* valueText;const char* player;const char* team;const char* week;};
inline constexpr Row Rows[64]={
    {Scope::Season, 0, 5477, 2013, "5477", "Peyton Manning", "Denver Broncos", "N/A"}, // Denver Broncos
    {Scope::Season, 1, 55, 2013, "55", "Peyton Manning", "Denver Broncos", "N/A"}, // Denver Broncos
    {Scope::Season, 2, 42, 1962, "42", "George Blanda", "Houston Oilers", "N/A"}, // Houston Oilers
    {Scope::Season, 3, 733, 2022, "733", "Tom Brady", "T.B. Buccaneers", "N/A"}, // Tampa Bay Buccaneers
    {Scope::Season, 4, 490, 2022, "490", "Tom Brady", "T.B. Buccaneers", "N/A"}, // Tampa Bay Buccaneers
    {Scope::Season, 5, 99, 1939, "99", "Frank Filchock", "Wash. Redskins", "N/A"}, // Washington Redskins
    {Scope::Season, 6, 1225, 2011, "122.5", "Aaron Rodgers", "G.B. Packers", "N/A"}, // Green Bay Packers
    {Scope::Season, 7, 2105, 1984, "2105", "Eric Dickerson", "L.A. Rams", "N/A"}, // Los Angeles Rams
    {Scope::Season, 8, 28, 2006, "28", "LaDainian Tomlinson", "S.D. Chargers", "N/A"}, // San Diego Chargers
    {Scope::Season, 9, 416, 2006, "416", "Larry Johnson", "K.C. Chiefs", "N/A"}, // Kansas City Chiefs
    {Scope::Season, 10, 99, 1982, "99", "Tony Dorsett", "Dallas Cowboys", "N/A"}, // Dallas Cowboys
    {Scope::Season, 11, 84, 2006, "8.45", "Michael Vick", "Atl. Falcons", "N/A"}, // Atlanta Falcons
    {Scope::Season, 12, 1964, 2012, "1964", "Calvin Johnson", "Detroit Lions", "N/A"}, // Detroit Lions
    {Scope::Season, 13, 23, 2007, "23", "Randy Moss", "N.E. Patriots", "N/A"}, // New England Patriots
    {Scope::Season, 14, 149, 2019, "149", "Michael Thomas", "N.O. Saints", "N/A"}, // New Orleans Saints
    {Scope::Season, 15, 99, 1939, "99", "Andy Farkas", "Wash. Redskins", "N/A"}, // Washington Redskins
    {Scope::Season, 16, 325, 1947, "32.58", "Don Currivan", "Boston Yanks", "N/A"}, // Boston Yanks
    {Scope::Season, 17, 23, 2025, "23", "Myles Garrett", "Cle. Browns", "N/A"}, // Cleveland Browns
    {Scope::Season, 18, 14, 1952, "14", "Dick Lane", "L.A. Rams", "N/A"}, // Los Angeles Rams
    {Scope::Season, 19, 155, 1997, "155", "Ray Lewis", "Bal. Ravens", "N/A"}, // Baltimore Ravens
    {Scope::Season, 20, 44, 2011, "44", "David Akers", "S.F. 49ers", "N/A"}, // San Francisco 49ers
    {Scope::Season, 21, 52, 2011, "52", "David Akers", "S.F. 49ers", "N/A"}, // San Francisco 49ers
    {Scope::Season, 22, 68, 2025, "68", "Cam Little", "Jax. Jaguars", "N/A"}, // Jacksonville Jaguars
    {Scope::Season, 23, 100, 1991, "100", "Tony Zendejas", "L.A. Rams", "N/A"}, // Los Angeles Rams
    {Scope::Season, 24, 75, 2013, "75", "Matt Prater", "Denver Broncos", "N/A"}, // Denver Broncos
    {Scope::Season, 25, 75, 2013, "75", "Matt Prater", "Denver Broncos", "N/A"}, // Denver Broncos
    {Scope::Season, 26, 100, 2013, "100", "Matt Prater", "Denver Broncos", "N/A"}, // Denver Broncos
    {Scope::Season, 27, 114, 1981, "114", "Bob Parsons", "Chicago Bears", "N/A"}, // Chicago Bears
    {Scope::Season, 28, 98, 1969, "98", "Steve O'Neal", "New York Jets", "N/A"}, // New York Jets
    {Scope::Season, 29, 531, 2022, "53.1", "Ryan Stonehouse", "Tenn. Titans", "N/A"}, // Tennessee Titans
    {Scope::Season, 30, 51, 2016, "51", "Johnny Hekker", "L.A. Rams", "N/A"}, // Los Angeles Rams
    {Scope::Season, 31, 6, 1988, "6", "Harry Newsome", "Pitt. Steelers", "N/A"}, // Pittsburgh Steelers
    {Scope::Game, 0, 554, 1951, "554", "Norm Van Brocklin", "L.A. Rams", "1"}, // Los Angeles Rams
    {Scope::Game, 1, 7, 1943, "7", "Sid Luckman", "Chicago Bears", "9"}, // Chicago Bears
    {Scope::Game, 2, 8, 1950, "8", "Jim Hardy", "Chi. Cardinals", "2"}, // Chicago Cardinals
    {Scope::Game, 3, 70, 1994, "70", "Drew Bledsoe", "N.E. Patriots", "11"}, // New England Patriots
    {Scope::Game, 4, 47, 2020, "47", "Ben Roethlisberger", "Pitt. Steelers", "WC"}, // Pittsburgh Steelers
    {Scope::Game, 5, 99, 1939, "99", "Frank Filchock", "Wash. Redskins", "6"}, // Washington Redskins
    {Scope::Game, 6, 1583, 1947, "158.3", "Otto Graham", "Cle. Browns", "10"}, // Cleveland Browns
    {Scope::Game, 7, 296, 2007, "296", "Adrian Peterson", "Minn. Vikings", "9"}, // Minnesota Vikings
    {Scope::Game, 8, 6, 1929, "6", "Ernie Nevers", "Chi. Cardinals", "11"}, // Chicago Cardinals
    {Scope::Game, 9, 45, 1988, "45", "Jamie Morris", "Wash. Redskins", "16"}, // Washington Redskins
    {Scope::Game, 10, 99, 1982, "99", "Tony Dorsett", "Dallas Cowboys", "9"}, // Dallas Cowboys
    {Scope::Game, 11, 173, 2002, "17.3", "Michael Vick", "Atl. Falcons", "13"}, // Atlanta Falcons
    {Scope::Game, 12, 336, 1989, "336", "Flipper Anderson", "L.A. Rams", "12"}, // Los Angeles Rams
    {Scope::Game, 13, 5, 1950, "5", "Bob Shaw", "Chi. Cardinals", "3"}, // Chicago Cardinals
    {Scope::Game, 14, 21, 2009, "21", "Brandon Marshall", "Denver Broncos", "14"}, // Denver Broncos
    {Scope::Game, 15, 99, 1939, "99", "Andy Farkas", "Wash. Redskins", "6"}, // Washington Redskins
    {Scope::Game, 16, 630, 2000, "63.0", "Torry Holt", "St. Louis Rams", "4"}, // St. Louis Rams
    {Scope::Game, 17, 7, 1990, "7", "Derrick Thomas", "K.C. Chiefs", "10"}, // Kansas City Chiefs
    {Scope::Game, 18, 4, 1943, "4", "Sammy Baugh", "Wash. Redskins", "9"}, // Washington Redskins
    {Scope::Game, 19, 20, 2007, "20", "David Harris", "New York Jets", "9"}, // New York Jets
    {Scope::Game, 20, 8, 2007, "8", "Rob Bironas", "Tenn. Titans", "7"}, // Tennessee Titans
    {Scope::Game, 21, 9, 1967, "9", "Jim Bakken", "St.L. Cardinals", "2"}, // St. Louis Cardinals
    {Scope::Game, 22, 68, 2025, "68", "Cam Little", "Jax. Jaguars", "9"}, // Jacksonville Jaguars
    {Scope::Game, 23, 100, 2007, "100", "Rob Bironas", "Tenn. Titans", "7"}, // Tennessee Titans
    {Scope::Game, 24, 10, 2023, "10", "Jason Sanders", "Miami Dolphins", "3"}, // Miami Dolphins
    {Scope::Game, 25, 10, 1966, "10", "Charlie Gogolak", "Wash. Redskins", "12"}, // Washington Redskins
    {Scope::Game, 26, 100, 2023, "100", "Jason Sanders", "Miami Dolphins", "3"}, // Miami Dolphins
    {Scope::Game, 27, 16, 1998, "16", "Leo Araguz", "Oakland Raiders", "6"}, // Oakland Raiders
    {Scope::Game, 28, 98, 1969, "98", "Steve O'Neal", "New York Jets", "2"}, // New York Jets
    {Scope::Game, 29, 645, 2024, "64.5", "Ryan Rehkow", "Cin. Bengals", "1"}, // Cincinnati Bengals
    {Scope::Game, 30, 8, 1994, "8", "Mark Royals", "Pitt. Steelers", "10"}, // Pittsburgh Steelers
    {Scope::Game, 31, 3, 1975, "3", "Steve Broussard", "G.B. Packers", "1"}, // Green Bay Packers
};
constexpr const Row* Lookup(Scope scope,int ix) {
    if(ix<0||ix>=32||(scope!=Scope::Season&&scope!=Scope::Game))return nullptr;
    const auto& row=Rows[(scope==Scope::Game?32:0)+ix];
    return row.scope==scope&&row.psix==ix?&row:nullptr;
}
constexpr ReadStatus Status(int rc) {return rc==0?ReadStatus::Valid:rc==132?ReadStatus::Missing:ReadStatus::Failed;}
constexpr bool HistoricalWins(const Row* r,ReadStatus status,int nativeValue,int nativeYear,int currentYear) {
    if(!r||r!=Lookup(r->scope,r->psix)||currentYear<0||currentYear>29)return false;
    if(status==ReadStatus::Missing)return true;
    if(status!=ReadStatus::Valid||nativeYear<0||nativeYear>currentYear||nativeValue<0)return false;
    // All 32 native selectors are strict higher-is-new-record. Ties retain historical oldest value at native precision.
    return nativeValue<=r->scaledValue;
}
}
