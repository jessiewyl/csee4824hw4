#pragma once
#include "../../include/runner.hpp"
struct Record { uint32_t key; uint8_t payload[124]; };
static_assert(sizeof(Record) == 128);
