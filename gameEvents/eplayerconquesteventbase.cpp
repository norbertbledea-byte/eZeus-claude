#include "eplayerconquesteventbase.h"

#include "engine/egameboard.h"

#include <map>

// cheat: gods (other than Ares) that joined a player's war, extra strength per event
static std::map<const ePlayerConquestEventBase*, int> gGodWarBonus;
void eCheatAddGodToWar(const ePlayerConquestEventBase* e, const int s) { gGodWarBonus[e] += s; }
int eCheatGodWarBonus(const ePlayerConquestEventBase* e) {
    const auto it = gGodWarBonus.find(e);
    return it == gGodWarBonus.end() ? 0 : it->second;
}

ePlayerConquestEventBase::ePlayerConquestEventBase(
        const eCityId cid,
        const eGameEventType type,
        const eGameEventBranch branch,
        eGameBoard& board) :
    eArmyEventBase(cid, type, branch, board) {
    board.addConquest(this);
}

ePlayerConquestEventBase::~ePlayerConquestEventBase() {
    gGodWarBonus.erase(this);
    removeConquestEvent();
}

void ePlayerConquestEventBase::addAres() {
    mForces.fAres = true;
}

void ePlayerConquestEventBase::removeConquestEvent() {
    const auto board = gameBoard();
    if(!board) return;
    board->removeConquest(this);
}
