#include "eextendedgod.h"

#include "textures/egametextures.h"
#include "ejesustextures.h"
#include "characters/actions/egodworshippedaction.h"

eExtendedGod::eExtendedGod(eGameBoard& board,
                           const eGodTexs godTexs,
                           const eGodType gt) :
    eGod(board, gt),
    mGodTexs(godTexs) {}

std::shared_ptr<eTexture> eExtendedGod::getTexture(const eTileSize size) const {
    if(eIsJesus(this)) { // cheat: custom sprites for the protector
        if(const auto jt = eJesusTextures(size)) {
            const int oid = static_cast<int>(rotatedOrientation());
            const eTextureCollection* coll = nullptr;
            bool reverse = false, wrap = true, disappear = false;
            switch(actionType()) {
            case eCharacterActionType::stand:
                return jt->fWalk[oid].getTexture(0);
            case eCharacterActionType::bless:
            case eCharacterActionType::curse:
                wrap = false; coll = &jt->fBless[oid]; break;
            case eCharacterActionType::collect:
            case eCharacterActionType::fight2:
                wrap = false; coll = &jt->fFight[oid]; break;
            case eCharacterActionType::fight:
                coll = &jt->fFight[oid]; break;
            case eCharacterActionType::carry:
            case eCharacterActionType::walk:
                coll = &jt->fWalk[oid]; break;
            case eCharacterActionType::disappear:
            case eCharacterActionType::die:
                wrap = false; disappear = true; coll = &jt->fDisappear[0]; break;
            case eCharacterActionType::appear:
                wrap = false; reverse = true; coll = &jt->fDisappear[0]; break;
            default:
                return nullptr;
            }
            return eCharacter::getTexture(coll, wrap, reverse, disappear);
        }
    }
    const int id = static_cast<int>(size);
    const auto& charTexs = eGameTextures::gods()[id];
    const auto& atn = charTexs.*mGodTexs;
    const eTextureCollection* coll = nullptr;
    bool reverse = false;
    bool wrap = true;
    bool disappear = false;
    const int oid = static_cast<int>(rotatedOrientation());
    const auto a = actionType();
    switch(a) {
    case eCharacterActionType::stand:
        return atn.fWalk[oid].getTexture(0);
    case eCharacterActionType::bless:
    case eCharacterActionType::curse:
        wrap = false;
        coll = &atn.fBless[oid];
        break;
    case eCharacterActionType::collect:
    case eCharacterActionType::fight2:
        wrap = false;
        coll = &atn.fFight[oid];
        break;
    case eCharacterActionType::fight:
        wrap = true;
        coll = &atn.fFight[oid];
        break;
    case eCharacterActionType::carry:
    case eCharacterActionType::walk:
        coll = &atn.fWalk[oid];
        break;
    case eCharacterActionType::disappear:
    case eCharacterActionType::die:
        wrap = false;
        disappear = true;
        coll = &atn.fDisappear;
        break;
    case eCharacterActionType::appear:
        wrap = false;
        reverse = true;
        coll = &atn.fDisappear;
        break;
    default:
        return nullptr;
    }

    return eCharacter::getTexture(coll, wrap, reverse, disappear);
}
