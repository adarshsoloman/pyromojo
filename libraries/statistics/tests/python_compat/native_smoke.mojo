"""Small native entry point invoked by the Python compatibility smoke test."""

from std.collections import List

from mojo_statistics import mean, mode, quantiles


def main() raises:
    var values = List[Int64]()
    values.append(1)
    values.append(2)
    values.append(2)
    values.append(3)
    print(mean(values))
    print(mode(values))
    print(len(quantiles(values)))
