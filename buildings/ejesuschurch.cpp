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

#include <set>
#include "gameEvents/eplayerconquesteventbase.h"
void eCheatAddGodToWar(const ePlayerConquestEventBase* e, const int s);

std::string eJesusPray(eGameBoard& board, const eCityId cid) {
    board.waitUntilFinished();
    if(!eJesusExists(board, cid)) {
        eTile* tile = nullptr;
        auto cs = board.buildings(cid, eBuildingType::jesusChurchBig);
        const auto cs4 = board.buildings(cid, eBuildingType::jesusChurch);
        cs.insert(cs.end(), cs4.begin(), cs4.end());
        if(!cs.empty()) {
            const auto ct = cs[0]->centerTile();
            if(ct) {
                tile = eTileHelper::closestRoad(ct->x(), ct->y(), board);
                if(!tile) tile = ct;
            }
        }
        if(!tile) return "Build the Church of Jesus (F9) or press F8 over a road to call him";
        eSpawnJesus(board, cid, tile);
        return "Jesus has come to protect your city!";
    }
    const auto pid = board.cityIdToPlayerId(cid);
    const auto& conq = board.conquests(pid);
    if(conq.empty()) {
        return "Jesus protects your city. Send an army to war, then pray again and he will march with it.";
    }
    static std::set<const void*> sJoined;
    const void* const ev = conq[0];
    if(sJoined.count(ev)) return "Jesus already marches with your army.";
    sJoined.insert(ev);
    eCheatAddGodToWar(conq[0], 40);
    return "Jesus joined your army! Victory is near.";
}
