// Host stand-in (test/firmware_sim.cpp)
#pragma once
class MDNSResponder { public: bool begin(const char *); };
extern MDNSResponder MDNS;
