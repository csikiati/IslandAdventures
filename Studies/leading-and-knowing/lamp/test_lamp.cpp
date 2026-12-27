/* g++ -std=c++11 -Wall -Wextra -o test_lamp test_lamp.cpp && ./test_lamp */
#include "lamp.h"
#include <cstdio>
#include <cstdlib>
#include <cmath>

static int bad = 0, checks = 0;
#define CHECK(x) do { checks++; if (!(x)) { bad++; printf("line %d: %s\n", __LINE__, #x); } } while (0)

struct Day {                                   /* a coaster, a cup and a clock, four times a second */
  Lamp lamp; uint32_t ms = 0; double minute = 6 * 60; float grams = 0; uint8_t light = 0; bool well = true, over = false, button = false; float noise = .4f;
  explicit Day(const Plan &p = Plan()) : lamp(p) {}
  void run(double minutes) { long n = (long)(minutes * 240 + .5); for (long i = 0; i < n; i++) { ms += 250; minute += 1 / 240.; if (minute >= 1440) minute -= 1440;
      light = lamp.step(ms, (uint16_t)minute, grams + noise * ((rand() % 2001) / 1000.f - 1), well, over, button); } }
  void until(double m) { double d = m - minute; if (d < 0) d += 1440; run(d); }
  void drink(float ml) { float cup = grams; grams = 0; run(.25); grams = cup - ml; run(.1); }
  void fill(float to) { grams = 0; run(.5); grams = to; run(.1); }
};

int main() {
  srand(1);
  { Day d; d.fill(500); d.until(7 * 60); CHECK(d.light == 0);                                  /* dark before the day begins */
    d.until(8 * 60 + 35); CHECK(d.light == 0);                                                 /* 113 ml behind: not yet */
    d.until(8 * 60 + 45); CHECK(d.lamp.lit()); CHECK(d.light > 0 && d.light < 255);            /* it rises slowly */
    d.until(9 * 60); CHECK(d.light == 255); CHECK(d.lamp.times_lit() == 1);
    d.drink(60); CHECK(d.light == 0); CHECK(std::abs(d.lamp.today() - 60) <= 2);               /* one sip puts it out, though still behind */
    CHECK(d.lamp.behind((uint16_t)d.minute) > 60);
    d.run(25); CHECK(d.light == 0); d.run(60); CHECK(d.light > 0);                             /* rest, then it comes back */
  }
  { Day d; d.fill(500); d.until(9 * 60); CHECK(d.light == 255); d.button = true; d.run(1); CHECK(d.light == 255); }      /* a button does nothing */
  { Day d; d.fill(500); d.until(9 * 60); d.fill(500); CHECK(d.light == 255); CHECK(d.lamp.today() == 0); }                /* lifted, and not drunk from */
  { Day d; d.fill(300); d.until(9 * 60); d.fill(520); CHECK(d.lamp.today() == 0); d.drink(50); CHECK(std::abs(d.lamp.today() - 50) <= 2); }  /* a refill is no drink */
  { Day d; d.fill(600); d.until(9 * 60); d.drink(450); CHECK(d.lamp.today() == 0); }                                       /* poured away */
  { Day d; d.fill(600); d.until(9 * 60); for (int i = 0; i < 6; i++) { d.grams -= 8; d.run(.2); } CHECK(std::abs(d.lamp.today() - 48) <= 9); CHECK(d.light == 0); }  /* small sips by a straw add up */
  { Day d; d.fill(500); for (int h = 8; h < 21; h++) { d.until(h * 60); if (d.grams < 250) d.fill(500); d.drink(130); } CHECK(d.lamp.today() >= 1500); d.until(20 * 60 + 58); CHECK(d.light == 0);
    d.until(23 * 60); CHECK(d.light == 0); d.until(7 * 60 + 2); CHECK(d.lamp.today() == 0); CHECK(d.lamp.day_ago(0) >= 1500); }   /* the upper limit, the night, a new day */
  { Day d; d.fill(500); d.until(21 * 60 + 5); CHECK(d.light == 0); d.until(6 * 60); CHECK(d.light == 0); }                 /* nothing drunk all day: still dark at night */
  { Day d; d.fill(500); d.until(9 * 60); d.well = false; d.run(1); CHECK(d.light == 0); d.well = true; d.over = true; d.run(1); CHECK(d.light == 0); }   /* fails dark; turned over: off */
  { Day d; d.fill(60 + 150); d.until(9 * 60); d.drink(150); CHECK(std::abs(d.lamp.today() - 150) <= 2); }                 /* a light beaker, emptied */
  { Day d; d.fill(500); d.until(9 * 60); d.grams = 0; d.run(130); CHECK(d.light == 0); }                                   /* the cup is elsewhere */
  { Plan p; p.cup_g = 200; Day d(p); d.fill(210); d.until(9 * 60); CHECK(d.light == 0); d.fill(450); d.run(12); CHECK(d.light > 0);     /* nothing to drink, no light; filled, it comes */
    d.drink(240); CHECK(d.light == 0); d.run(120); CHECK(d.light == 0); }                                                    /* emptied: dark, though the day is far behind */
  { Day d; d.fill(210); d.until(9 * 60); CHECK(d.light == 255); }                                                            /* not set: an empty cup may send one to the tap */
  { Plan p; p.lit_by = BY_CLOCK; p.out_by = BY_TIME; Day d(p); d.fill(500); d.until(8 * 60 + 40); CHECK(d.light > 0); d.until(8 * 60 + 55); CHECK(d.light == 0); d.drink(200); d.until(10 * 60 + 5); CHECK(d.light > 0); }
  { Plan p; p.out_by = BY_BUTTON; Day d(p); d.fill(500); d.until(9 * 60); d.drink(60); CHECK(d.light == 255); d.button = true; d.run(.1); CHECK(d.light == 0); }
  { /* a hundred days of a forgetful person who answers the light 6 times in 10: does it ever shine at night, above the limit or right after a drink? */
    Plan p; Day d(p); d.fill(500); long wrong = 0, lit = 0; double since = 1e9;
    for (int day = 0; day < 100; day++) for (int m = 0; m < 1440; m += 5) { if (d.grams < 250) d.fill(500); bool drinks = (d.light > 100 && rand() % 100 < 12) || (d.minute > 420 && d.minute < 1260 && rand() % 1000 < 12);
        if (drinks) { d.drink(40 + rand() % 120); since = 0; } d.run(5 - (drinks ? .35 : 0)); since += 5; if (d.light) { lit++; if (d.minute < 420 || d.minute >= 1260 || d.lamp.today() >= 1500 || since < 30) wrong++; } }
    CHECK(lit > 0); CHECK(wrong == 0); }
  printf("%d checks, %d failed; the lamp needs %u bytes\n", checks, bad, (unsigned)sizeof(Lamp));
  return bad != 0;
}
