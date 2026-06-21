##############################
# AFPT.py

# concrete strategy classes

import numpy
from dataclasses import dataclass, replace
from typing import Any, Callable, Protocol


# Input for strategies
#
# pool is nullable with default Null val
# So that Standardise and Randomise can share input data
# Just leave pool out of Standardise inputs when calling

# instantiate once instead of per strategy instance
_rng = numpy.random.default_rng()

# sentinel values, according to FP-Stalker spec
ZERO_VALUES = {
    # hasJsActivated() checks timezoneJS != "no JS"
    "timezoneJS": "no JS",
    "pluginsJS": "no JS",
    "pluginsJSHashed": "no JS",
    "resolutionJS": "no JS",
    "platformJS": "no JS",
    "cookiesJS": "no JS",
    "dntJS": "no JS",
    "localJS": "no JS",
    "sessionJS": "no JS",
    "adBlock": "no JS",
    "vendorWebGLJS": "no JS",
    "rendererWebGLJS": "no JS",
    "canvasJSHashed": "no JS",
    # hasFlashActivated() expects the following strings
    "fontsFlash": "Flash not detected",
    "fontsFlashHashed": "Flash not detected",
    "platformFlash": "Flash not detected",
    "languageFlash": "Flash not detected",
    "resolutionFlash": "Flash not detected",
    # HTTP attributes zero to emtpy value
    # These are string-compared or Levenshtein-compared (whatever that is), so just using empty string should work
    "userAgentHttp": "",
    "acceptHttp": "",
    "languageHttp": "",
    "encodingHttp": "",
    "orderHttp": "",
    "connectionHttp": "",
    # browserVersion is derived from UA parsing so zeroing the UA covers it,
    # but if that doesnt work just delete the comment here
    #  "browserVersion": "0",
    #  "osDetailed": "Other",
}


@dataclass
class StrategyInput:
    value: str
    attribute: str = ""
    pool: dict[str, int] | None = None
    # parsing and serialisation plugins passed via dataclass
    parse_and_serialise: tuple[Callable, Callable] | None = None


# interface for all strats
class Strategy(Protocol):
    def apply(self, data: StrategyInput | None) -> Any: ...


# Concrete Strategies


class ZeroStrategy:
    # Zero expects incoming data to null, as the value is not required
    def apply(self, data: StrategyInput | None = None):
        attribute = data.attribute if data is not None else None

        # fetch the correct sentinel from dict above
        return ZERO_VALUES.get(attribute, "")


class StandardiseStrategy:
    # Standardise expects incoming data to be a single value, that it should be Standardised to
    def apply(self, data: StrategyInput):
        if data.value is not None:
            return data.value
        else:
            raise ValueError("StandardiseStrategy requires value")


class RandomiseStrategy:
    def apply(self, data: StrategyInput) -> Any:
        if data.value is None or data.pool is None:
            print(f"{data}")
            raise ValueError(
                "RandomiseStrategy requires values for data.value and data.pool"
            )

        else:
            parse, serialise = data.parse_and_serialise
            current_values = parse(data.value)
            num_values = len(current_values)

            # if the fingerprints value was empty, just keep it that way
            # Modifying the number of values that it has seems like another moving part in
            # an already complicated experiment and this feels defensible
            if num_values == 0:
                return data.value

            # filter current values to ensure proper randomisation, and then store in list
            filtered = [
                (k, v) for k, v in data.pool.items() if k not in set(current_values)
            ]

            if len(filtered) < num_values:
                #  print(
                #      "Warning, pool too small to randomise after filtering, skipping attribute"
                #  )
                return data.value

            # this is kinda neat
            keys, weights = zip(*filtered)

            # normalise the weights
            weights = numpy.array(weights, dtype=numpy.float64)
            weights /= weights.sum()

            # sample new values
            new = _rng.choice(keys, size=num_values, replace=False, p=weights)

            return serialise(new)
