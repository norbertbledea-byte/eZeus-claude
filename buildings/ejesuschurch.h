#ifndef EJESUSCHURCH_H
#define EJESUSCHURCH_H

#include "ebuilding.h"

// Custom building (cheat): the Church of Jesus, 4x4. Keeps the protector
// "Jesus" alive in its city: if he is missing, the church brings him back.
class eJesusChurch : public eBuilding {
public:
    eJesusChurch(eGameBoard& board, const eCityId cid, const bool big = true);

    std::shared_ptr<eTexture> getTexture(const eTileSize size) const override;
    void timeChanged(const int by) override;

    static const int sDrachmaCost = 2920; // same as Zeus' sanctuary
    static const int sMarbleCost = 48;
private:
    int mCheck = 0;
};

// "Pray to Jesus": summons him if missing, or sends him with the army on its way.
// Returns the message to show.
std::string eJesusPray(eGameBoard& board, const eCityId cid);

#endif // EJESUSCHURCH_H
