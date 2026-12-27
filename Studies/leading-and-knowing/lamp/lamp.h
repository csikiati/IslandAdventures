/* A lamp that goes out when you drink: the thinking part, with no hardware in it, so that it can be tested on any computer.

   A coaster weighs a cup. When the person has fallen behind on drinking, a warm light comes up slowly. It goes out by itself at the
   next sip, and by nothing else. There is no button to silence it; whoever does not want it turns the coaster over, and it is off.

   The rules, and what each is for:
     1. Lit by need, not by the clock: by how far behind the day's plan the person is. A sign that comes when nothing is needed teaches nothing.
     2. Out by the act, at once: a sip of 20 ml puts it out, however far behind the person still is. What ends the light is what is learned.
     3. Gentle: it rises over ten minutes and is never bright, never red, never blinking, and makes no sound.
     4. Dark at night, and dark for the rest of the day at the day's upper limit.
     5. When anything is wrong (no cup, a broken scale, a low battery) it is dark. It never warns about itself with light.
     6. It keeps its few numbers to itself: seven days of amounts, read by whoever holds it. There is no radio.
     7. For somebody who cannot fill the cup alone, it is dark while the cup is empty (`cup_g`): a light that nothing can be done about
        teaches that nothing can be done.

   Not a medical device. The day's amounts are set by whoever is responsible for the person's care, and people who must limit
   what they drink (some heart and kidney illness) should not be given it without their doctor. */
#ifndef LAMP_H
#define LAMP_H
#include <stdint.h>
#include <string.h>

enum LitBy : uint8_t { BY_NEED, BY_CLOCK, NEVER };                     /* the other choices are there for a fair trial, not for use */
enum OutBy : uint8_t { BY_DRINK, BY_BUTTON, BY_TIME };

struct Plan {
  uint16_t day_ml = 1000;          /* what should be drunk from this cup in a day; meals and other cups come on top */
  uint16_t most_ml = 1500;         /* above this it stays dark until the next morning */
  uint16_t wake = 7 * 60;          /* minutes after midnight */
  uint16_t bed = 21 * 60;
  uint16_t behind_ml = 120;        /* how far behind the plan lights the lamp */
  uint16_t sip_ml = 20;            /* the smallest drink that counts, and that puts the light out */
  uint16_t rest_min = 30;          /* dark at least this long after a drink */
  uint16_t rise_min = 10;          /* from dark to its full, gentle light */
  uint16_t every_min = 90;         /* BY_CLOCK only */
  uint16_t shines_min = 20;        /* BY_TIME only, and how long a clock lamp shines */
  uint16_t empty_cup_g = 20;       /* anything lighter on the coaster is not a cup (a light plastic beaker weighs 30 to 60) */
  uint16_t gulp_most_ml = 400;     /* a larger loss of weight at once was poured away or is another cup */
  uint16_t cup_g = 0;              /* what the empty cup weighs, for somebody who cannot fill it alone; 0: not set, and an empty cup is lit as a full one */
  LitBy lit_by = BY_NEED;
  OutBy out_by = BY_DRINK;
};

class Lamp {
 public:
  explicit Lamp(const Plan &p = Plan()) : plan(p) { memset(days, 0, sizeof days); }

  /* Call about four times a second. `ms` counts up; `minute` is the minute of the day (0 to 1439); grams is what the scale says.
     `well` is false when the scale or the battery is not to be trusted. Returns the light, 0 (dark) to 255 (full, still gentle). */
  uint8_t step(uint32_t ms, uint16_t minute, float grams, bool well = true, bool upside_down = false, bool button = false) {
    if (minute != minute_ && minute_ != 0xffff && minute == plan.wake) new_day();
    if (minute != minute_) { minute_ = minute; minutes_++; if (lit_ && shines_ < 0xffff) shines_++; }
    if (!well || upside_down) { steady_ = 0; have_cup_ = false; before_ = -1; return dark(); }
    weigh(ms, grams);
    if (drank_now_) { drank_now_ = false; last_drink_ = minutes_; if (plan.out_by == BY_DRINK) lit_ = false; }
    if (button && plan.out_by == BY_BUTTON && lit_) { lit_ = false; last_out_ = minutes_; }
    if (lit_ && plan.out_by == BY_TIME && shines_ >= plan.shines_min) { lit_ = false; last_out_ = minutes_; }
    bool day = plan.wake <= minute && minute < plan.bed, enough = today_ >= plan.most_ml;
    if (!day || enough || plan.lit_by == NEVER || missing_long() || nothing_left()) return dark();
    if (!lit_) {
      bool rested = minutes_ - last_drink_ >= plan.rest_min && minutes_ - last_out_ >= plan.rest_min;
      bool wants = plan.lit_by == BY_NEED ? behind(minute) >= plan.behind_ml : (minute - plan.wake) % plan.every_min == 0 && minute > plan.wake;
      if (rested && wants) { lit_ = true; lit_at_ = ms; shines_ = 0; times_++; }
    }
    if (!lit_) return 0;
    uint32_t rise = (uint32_t)plan.rise_min * 60000UL, on = ms - lit_at_;
    return on >= rise ? 255 : (uint8_t)(255ULL * on / rise);
  }

  /* how many millilitres the person is behind a straight line from getting up to going to bed */
  int behind(uint16_t minute) const {
    if (minute < plan.wake) return 0;
    uint32_t gone = minute < plan.bed ? minute - plan.wake : plan.bed - plan.wake;
    return (int)((uint32_t)plan.day_ml * gone / (plan.bed - plan.wake)) - (int)today_;
  }
  uint16_t today() const { return today_; }
  uint16_t times_lit() const { return times_; }
  bool lit() const { return lit_; }
  uint16_t day_ago(uint8_t n) const { return n < 7 ? days[n] : 0; }     /* 0: yesterday */
  Plan plan;

 private:
  void new_day() { memmove(days + 1, days, sizeof days - sizeof days[0]); days[0] = today_; today_ = 0; times_ = 0; }
  uint8_t dark() { lit_ = false; return 0; }
  bool nothing_left() const { return plan.cup_g && before_ >= 0 && before_ < plan.cup_g + 1.5f * plan.sip_ml; }
  bool missing_long() const { return !have_cup_ && minutes_ - gone_at_ >= 120; }          /* the cup has been elsewhere for two hours */

  /* A drink is a cup that was lifted and came back lighter. A weight counts when it has stood still for a second. */
  void weigh(uint32_t ms, float g) {
    float d = g - last_; last_ = g;
    if (d > 2 || d < -2) { steady_ = 0; moved_ = ms; return; }
    if (steady_ < 255) steady_++;
    if (ms - moved_ < 1000 || steady_ < 3) return;
    if (g < plan.empty_cup_g) { if (have_cup_) { have_cup_ = false; gone_at_ = minutes_; } return; }
    if (!have_cup_) {
      have_cup_ = true;
      if (before_ >= 0) { float lost = before_ - g; if (lost >= plan.sip_ml && lost <= plan.gulp_most_ml) { today_ += (uint16_t)(lost + .5f); drank_now_ = true; } }
    } else if (before_ >= 0 && before_ - g >= plan.sip_ml && before_ - g <= plan.gulp_most_ml) {      /* a straw: never lifted */
      today_ += (uint16_t)(before_ - g + .5f); drank_now_ = true;
    } else if (before_ >= 0 && g < before_ && before_ - g < plan.sip_ml) return;                      /* small sips add up before they count */
    before_ = g;
  }

  uint16_t days[7], today_ = 0, times_ = 0, minute_ = 0xffff, shines_ = 0;
  uint32_t minutes_ = 100000, last_drink_ = 0, last_out_ = 0, gone_at_ = 0, lit_at_ = 0, moved_ = 0;
  float last_ = 0, before_ = -1;
  uint8_t steady_ = 0;
  bool have_cup_ = false, lit_ = false, drank_now_ = false;
};
#endif
