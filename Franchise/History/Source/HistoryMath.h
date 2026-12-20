#pragma once
namespace FranchiseHistory {
struct Record { int wins,losses,ties,percentage; };
struct Baseline { int wins,losses,ties,winningSeasons; };
constexpr Record Add(Record native,Baseline baseline) {
    native.wins+=baseline.wins;
    native.losses+=baseline.losses;
    native.ties+=baseline.ties;
    const int games=native.wins+native.losses+native.ties;
    native.percentage=games?500*(2*native.wins+native.ties)/games:0;
    return native;
}
}
