#include "../Runtime/InstalledFeatures.h"
#include <cstdlib>
#include <cstdio>

int main(int argc,char** argv) {
    if(argc!=3)return 1;
    const unsigned expectMask=std::strtoul(argv[1],nullptr,10);
    const unsigned expectEnabled=std::strtoul(argv[2],nullptr,10);
    using Gameplay::InstalledFeature;
    const auto mask=Gameplay::ReadFeatureMask();
    const unsigned enabled=
        (Gameplay::FeatureInstalled(InstalledFeature::Franchise,L"Franchise2026.enabled")?1u:0u) |
        (Gameplay::FeatureInstalled(InstalledFeature::History,L"FranchiseHistory.enabled")?2u:0u) |
        (Gameplay::FeatureInstalled(InstalledFeature::SkipVideos,L"SkipStartupVideos.enabled")?4u:0u);
    if(mask!=expectMask || enabled!=expectEnabled) {
        std::fprintf(stderr,"mask=%u enabled=%u, expected %u %u\n",mask,enabled,expectMask,expectEnabled);
        return 1;
    }
    return 0;
}
