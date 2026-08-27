# ClassCarry

ClassCarry is an offline command-line compiler for school-bag logistics. It combines a
timetable, item weights, home/locker locations, locker-access moments, and homework needs into
a deterministic minimum-carry plan. If the constraints conflict, it reports a proven reason
instead of silently dropping a required item.

Version 0.1.0 is being built against the contract in [docs/spec.md](docs/spec.md).

ClassCarry does not provide medical advice. The weight ceiling is supplied by the user.
