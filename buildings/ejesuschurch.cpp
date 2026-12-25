#include "ejesuschurch.h"

#include "engine/egameboard.h"
#include "textures/egametextures.h"
#include "egamedir.h"
#include "etilehelper.h"
#include "characters/actions/egodworshippedaction.h"

eJesusChurch::eJesusChurch(eGameBoard& board, const eCityId cid, const bool big) :
    eBuilding(board, big ? eBuildingType::jesusChurchBig : eBuildingType::jesusChurch,
              big ? 6 : 4, big ? 6 : 4, cid) {}

std::shared_ptr<eTexture> eJesusChurch::getTexture(const eTileSize size) const {
    static std::shared_ptr<eTexture> sTexsAll[2][4];
    static bool sTriedAll[2][4] = {{false, false, false, false}, {false, false, false, false}};
    const int big = type() == eBuildingType::jesusChurchBig ? 1 : 0;
    auto& sTexs = sTexsAll[big];
    auto& sTried = sTriedAll[big];
    const int id = static_cast<int>(size);
    if(id < 0 || id > 3) return nullptr;
    if(!sTried[id]) {
        sTried[id] = true;
        static const char* const names[4] = {"15", "30", "45", "60"};
        const auto& texs = eGameTextures::buildings();
        if(id < static_cast<int>(texs.size())) {
            const auto r = texs[id].fRenderer;
            const auto path = eGameDir::exeDir() + (big ? "../Jesus/church6_" : "../Jesus/church_") + names[id] + ".png";
            const auto t = std::make_shared<eTexture>();
            if(t->load(r, path)) sTexs[id] = t;
        }
    }
    return sTexs[id];
}

void eJesusChurch::timeChanged(const int by) {
    mCheck += by;
    if(mCheck < 1500) return;
    mCheck = 0;
    auto& board = getBoard();
    const auto cid = cityId();
    if(eJesusExists(board, cid)) return;
    const auto ct = centerTile();
    if(!ct) return;
    const auto road = eTileHelper::closestRoad(ct->x(), ct->y(), board);
    eSpawnJesus(board, cid, road ? road : ct);
}
