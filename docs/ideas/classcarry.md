# ClassCarry idea brief

## How might we

How might we help a student carry only the materials actually needed while respecting the real
timetable, locker access, home location, and homework constraints—without an account, cloud
service, sensor, or opaque recommendation?

## Audience and moment

The first user is a student or parent planning a week before school. A school coordinator can
also use it to test whether a proposed locker policy makes a timetable physically workable.
The user already knows the books, approximate weights, class order, and when the locker can be
opened.

## Explored directions

1. A timetable-derived checklist was rejected because mobile apps and reminder integrations
   already cover it, and a checklist cannot establish whether the schedule is feasible.
2. A sensor-equipped smart bag was rejected because it adds hardware, pairing, and a narrow
   adoption path before proving value.
3. A medical backpack-weight recommender was rejected because it would turn user-provided
   planning data into health guidance outside this project's scope.
4. A general vehicle-routing solver was rejected because it would hide the school-specific
   location and access model behind a generic optimization surface.

## Selected concept

ClassCarry compiles a small JSON schedule into explicit pickup, locker-swap, class, return-home,
and homework steps. An exact state-space search minimizes, in order:

1. peak total bag weight;
2. total bag-weight exposure across modeled carry/class steps;
3. number of item transfers.

A valid plan can be audited in JSON, opened as a script-free HTML report, or imported from CSV.
An impossible plan returns a structural diagnostic. An exhausted search budget returns a
separate incomplete verdict and is never mislabeled as impossible.

## Assumptions accepted for v0.1.0

- Users can weigh or reasonably estimate each item.
- Locker access can be expressed before named periods and optionally after school.
- One bag, one home storage location, and one school locker cover the first useful workflow.
- The weight ceiling is a planning input chosen outside ClassCarry.
- The user's instruction to “自由发挥” delegates the reversible choices of Python, JSON, MIT,
  and GitHub-Release-only distribution for the first version.

## Explicit non-goals

No GUI, calendar sync, notifications, accounts, cloud storage, tracking hardware, route planning,
multi-student optimization, or health recommendation.
