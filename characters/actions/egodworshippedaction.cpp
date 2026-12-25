#include "egodworshippedaction.h"

#include "characters/actions/edefendcityaction.h"
#include "characters/actions/emovetoaction.h"
#include "characters/actions/eheroaction.h"
#include "vec2.h"
#include "enumbers.h"

eGodWorshippedAction::eGodWorshippedAction(eCharacter* const c) :
    eGodAction(c, eCharActionType::godWorshippedAction) {}

bool eIsJesus(const eCharacter* const c) {
    if(!c || c->type() != eCharacterType::zeus) return false;
    const auto a = dynamic_cast<eGodWorshippedAction*>(c->action());
    return a && a->permanent();
}

bool eJesusExists(eGameBoard& board, const eCityId cid) {
    for(const auto ch : board.characters()) {
        if(!ch || ch->dead()) continue;
        if(ch->onCityId() != cid) continue;
        if(eIsJesus(ch)) return true;
    }
    return false;
}

eCharacter* eSpawnJesus(eGameBoard& board, const eCityId cid, eTile* const tile) {
    if(!tile) return nullptr;
    const auto god = eGod::sCreateGod(eGodType::zeus, board);
    god->setBothCityIds(cid);
    god->setAttitude(eGodAttitude::worshipped);
    god->changeTile(tile);
    const auto a = e::make_shared<eGodWorshippedAction>(god.get());
    a->setPermanent(true);
    god->setAction(a);
    a->increment(1);
    return god.get();
}

void eGodWorshippedAction::increment(const int by) {
    const int blessPeriod = eNumbers::sGodWorshippedBlessPeriod;
    const int blessRange = eNumbers::sGodWorshippedBlessRange;
    const bool r = lookForTargetedBlessCurse(by, mLookForBless,
                                             blessPeriod, blessRange, 1);
    if(!r) {
        const int attackPeriod = mPermanent ? 400 : eNumbers::sGodWorshippedSoldierAttackPeriod;
        const int attackRange = mPermanent ? 20 : eNumbers::sGodWorshippedSoldierAttackRange;
        const bool r = lookForSoldierAttack(by, mLookForSoldierAttack,
                                            attackPeriod, attackRange);
        if(!r) {
            if(mStage != eGodWorshippedStage::defend &&
               mStage != eGodWorshippedStage::huntMonster &&
               mStage != eGodWorshippedStage::fightMonster) {
                const auto t = type();
                if(t == eGodType::apollo || mPermanent) {
                    const int lookForMonsterCheck = mPermanent ? 1000 : 10000;
                    mLookForMonster += by;
                    if(mLookForMonster > lookForMonsterCheck) {
                        mLookForMonster -= lookForMonsterCheck;
                        lookForMonster();
                    }
                }
                const int lookForCityDefenseCheck = mPermanent ? 500 : 5000;
                mLookForCityDefense += by;
                if(mLookForCityDefense > lookForCityDefenseCheck) {
                    mLookForCityDefense -= lookForCityDefenseCheck;
                    defendCity();
                }
            }
        }
    }
    if(mStage == eGodWorshippedStage::huntMonster) {
        lookForMonsterFight();
    }

    eGodAction::increment(by);
}

bool eGodWorshippedAction::decide() {
    const auto c = character();
    switch(mStage) {
    case eGodWorshippedStage::none:
        mStage = eGodWorshippedStage::appear;
        if(!c->tile()) randomPlaceOnBoard();
        if(!c->tile()) {
            c->kill();
        } else {
            appear();
        }
        break;
    case eGodWorshippedStage::defend:
    case eGodWorshippedStage::huntMonster:
    case eGodWorshippedStage::fightMonster:
    case eGodWorshippedStage::appear:
        mStage = eGodWorshippedStage::goTo1;
        goToTarget();
        break;
    case eGodWorshippedStage::goTo1: {
        mStage = eGodWorshippedStage::patrol1;
        const auto tile = c->tile();
        const int len = tile->roadLength(5);
        if(len >= 5) patrol();
        else moveAround();
    }   break;
    case eGodWorshippedStage::patrol1:
        mStage = eGodWorshippedStage::goTo2;
        goToTarget();
        break;
    case eGodWorshippedStage::goTo2: {
        mStage = eGodWorshippedStage::patrol2;
        const auto tile = c->tile();
        const int len = tile->roadLength(5);
        if(len >= 5) patrol();
        else moveAround();
    }   break;
    case eGodWorshippedStage::patrol2:
        if(mPermanent) { // the protector never leaves the city
            mStage = eGodWorshippedStage::goTo1;
            goToTarget();
            break;
        }
        mStage = eGodWorshippedStage::disappear;
        disappear();
        break;
    case eGodWorshippedStage::disappear:
        c->kill();
        break;
    }
    return true;
}

void eGodWorshippedAction::lookForMonster() {
    const auto& board = eGodWorshippedAction::board();
    const auto& ms = board.monsters(onCityId());
    for(const auto m : ms) {
        if(m->dead()) continue;
        huntMonster(m, false);
    }
}

void eGodWorshippedAction::read(eReadStream& src) {
    eGodAction::read(src);
    int st;
    src >> st; // stage, +1000 marks the permanent protector (save-compatible)
    mPermanent = st >= 1000;
    mStage = static_cast<eGodWorshippedStage>(st % 1000);
    src >> mLookForBless;
    src >> mLookForSoldierAttack;
    src >> mLookForCityDefense;
    src >> mLookForMonster;
}

void eGodWorshippedAction::write(eWriteStream& dst) const {
    eGodAction::write(dst);
    dst << (static_cast<int>(mStage) + (mPermanent ? 1000 : 0));
    dst << mLookForBless;
    dst << mLookForSoldierAttack;
    dst << mLookForCityDefense;
    dst << mLookForMonster;
}

void eGodWorshippedAction::defendCity() {
    auto& board = eGodWorshippedAction::board();
    const auto cid = cityId();
    const auto i = board.invasionToDefend(cid);
    if(!i) return;
    mStage = eGodWorshippedStage::defend;
    const auto c = character();
    const auto da = e::make_shared<eDefendCityAction>(c);
    setCurrentAction(da);
}

void eGodWorshippedAction::lookForMonsterFight() {
    const auto c = character();
    const auto ct = c->tile();
    if(!ct) return;
    const int tx = ct->x();
    const int ty = ct->y();
    auto& board = c->getBoard();
    const auto tid = c->teamId();
    const int range = 5;
    for(int i = -range; i <= range; i++) {
        for(int j = -range; j <= range; j++) {
            const auto t = board.tile(tx + i, ty + j);
            if(!t) continue;
            const auto& chars = t->characters();
            for(const auto& cc : chars) {
                if(cc->dead()) continue;
                const auto cctype = cc->type();
                bool monster;
                eMonster::sCharacterToMonsterType(cctype, &monster);
                if(!monster) continue;
                const auto cctid = cc->teamId();
                if(!eTeamIdHelpers::isEnemy(cctid, tid)) continue;
                const auto m = static_cast<eMonster*>(cc.get());
                const bool r = fightMonster(m);
                if(r) return;
            }
        }
    }
}

bool eGodWorshippedAction::fightMonster(eMonster* const m) {
    const auto c = character();
    const vec2d cpos{c->absX(), c->absY()};
    const vec2d mpos{m->absX(), m->absY()};
    const vec2d posdif = mpos - cpos;
    const double dist = posdif.length();
    const double range = 5.;
    if(dist > range) return false;
    const auto angle = posdif.angle();
    const auto o = sAngleOrientation(angle);
    c->setOrientation(o);
    c->setActionType(eCharacterActionType::fight);
    stdsptr<eCharacterAction> ca;
    const int fightTime = 5000;
    const int attackTime = eGod::sGodAttackTime(type());
    const auto gm = e::make_shared<eGodMonsterActionInd>(c);
    gm->spawnTimedMissiles(eCharacterActionType::fight,
                           c->type(), attackTime, m,
                           nullptr, nullptr, nullptr,
                           fightTime);
    ca = gm;
    const auto mdie = std::make_shared<eHA_fightMonsterDie>(
                          board(), m);
    ca->setFailAction(mdie);
    ca->setFinishAction(mdie);
    setCurrentAction(ca);

    mStage = eGodWorshippedStage::fightMonster;

    return true;
}

void eGodWorshippedAction::huntMonster(eMonster* const m, const bool second) {
    const auto mt = m->tile();
    if(!mt) return;
    const auto mtype = m->type();

    const auto c = character();

    const auto finish = std::make_shared<eGWA_huntMonsterFinish>(
                            board(), this);

    const auto a = e::make_shared<eMoveToAction>(c);
    a->setStateRelevance(eStateRelevance::buildings |
                         eStateRelevance::terrain);
    a->setFailAction(finish);
    a->setFinishAction(finish);
    const stdptr<eGodWorshippedAction> tptr(this);
    const stdptr<eMonster> mptr(m);
    a->setFoundAction([tptr, mptr, this, a, c, second]() {
        if(!tptr || !mptr) return;
        if(second) {
            mStage = eGodWorshippedStage::huntMonster;
            c->setActionType(eCharacterActionType::walk);
        } else {
            huntMonster(mptr, true);
        }
    });
    a->setRemoveLastTurn(true);
    a->setWait(false);
    if(mtype == eCharacterType::scylla ||
       mtype == eCharacterType::kraken) {
        a->start(mt, eWalkableObject::sCreateWaterAndDefault());
    } else {
        a->start(mt, eWalkableObject::sCreateDefault());
    }
    if(second) {
        setCurrentAction(a);
    }
}
