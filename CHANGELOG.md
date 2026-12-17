# Changelog

## [1.6.0](https://github.com/pantherale0/ha-samsungehs/compare/v1.5.0...v1.6.0) (2026-12-17)


### Features

* expose DHW limits and installer settings (FSV 1051, 3021-3023, 40xx) ([#79](https://github.com/pantherale0/ha-samsungehs/issues/79)) ([0fd1851](https://github.com/pantherale0/ha-samsungehs/commit/0fd18510a1ab8694b016e71f917fc5aa1354344d))

## [1.5.0](https://github.com/pantherale0/ha-samsungehs/compare/v1.4.0...v1.5.0) (2026-12-10)


### Features

* add a "Hot water heating" binary sensor ([#77](https://github.com/pantherale0/ha-samsungehs/issues/77)) ([28846d8](https://github.com/pantherale0/ha-samsungehs/commit/28846d85cea63d9d725a7d98805500a0edaa3362))
* expose FSV 1061 and 1063 (heating hysteresis) as number entities ([#74](https://github.com/pantherale0/ha-samsungehs/issues/74)) ([6791c99](https://github.com/pantherale0/ha-samsungehs/commit/6791c99d9af5be55e97a3099df29625650eaeef9))


### Bug Fixes

* limit the climate target to +5 °C in water law offset mode ([#75](https://github.com/pantherale0/ha-samsungehs/issues/75)) ([3c6dcfb](https://github.com/pantherale0/ha-samsungehs/commit/3c6dcfb913d85e4d7efa51d25d81f89e3ee96b5b))
* poll the select and switch settings that were only read at start-up ([#78](https://github.com/pantherale0/ha-samsungehs/issues/78)) ([1f1d2c4](https://github.com/pantherale0/ha-samsungehs/commit/1f1d2c482d6ea17d95395a628777ae12a5161843))

## [1.4.0](https://github.com/pantherale0/ha-samsungehs/compare/v1.3.2...v1.4.0) (2026-12-06)


### Features

* confirm climate and water heater writes by reading them back ([#57](https://github.com/pantherale0/ha-samsungehs/issues/57)) ([0cb79e6](https://github.com/pantherale0/ha-samsungehs/commit/0cb79e6e955678c69bfc96539246240344b8bf3b))
* poll settings every 15 minutes ([#68](https://github.com/pantherale0/ha-samsungehs/issues/68)) ([9b26f3f](https://github.com/pantherale0/ha-samsungehs/commit/9b26f3fdfcbce07fef29d8073acb5f9f44c5f31a))


### Bug Fixes

* log in to gh with token before configuring git auth ([#70](https://github.com/pantherale0/ha-samsungehs/issues/70)) ([e0aeb27](https://github.com/pantherale0/ha-samsungehs/commit/e0aeb27dfe90b4f21d01a9a421b1c524de92a317))
* show remote room sensors as unavailable when none is connected ([#72](https://github.com/pantherale0/ha-samsungehs/issues/72)) ([03a8974](https://github.com/pantherale0/ha-samsungehs/commit/03a8974590215fd9faf9b7b94b3c8dc973536456))
* update entities only for the messages they use ([#54](https://github.com/pantherale0/ha-samsungehs/issues/54)) ([64ea9f5](https://github.com/pantherale0/ha-samsungehs/commit/64ea9f5672f4dad52a106c6bbef2dd4c4041c8c4))
* use the native_ temperature members on the water heater ([#58](https://github.com/pantherale0/ha-samsungehs/issues/58)) ([9d38557](https://github.com/pantherale0/ha-samsungehs/commit/9d38557bb59d78b9ca930cdb0df7461b10528d06))

## [1.3.2](https://github.com/pantherale0/ha-samsungehs/compare/v1.3.1...v1.3.2) (2026-12-02)


### Bug Fixes

* base the climate action on the compressor and the 3-way valve ([#56](https://github.com/pantherale0/ha-samsungehs/issues/56)) ([9cb4fc6](https://github.com/pantherale0/ha-samsungehs/commit/9cb4fc6ce844680c9f33766605c2b71e43ed0933))
* ignore broadcast channels when discovering devices ([#52](https://github.com/pantherale0/ha-samsungehs/issues/52)) ([6409325](https://github.com/pantherale0/ha-samsungehs/commit/64093251ceabf0909ae8a5231991cacbdae69392))
* missing icons and diagnostics ([#39](https://github.com/pantherale0/ha-samsungehs/issues/39)) ([15a78fd](https://github.com/pantherale0/ha-samsungehs/commit/15a78fd25b79fca79fc276e59a365b9cafe7e7e3))
* poll DHW operating and booster heater ([#49](https://github.com/pantherale0/ha-samsungehs/issues/49)) ([3f62778](https://github.com/pantherale0/ha-samsungehs/commit/3f62778bc46ec71f14843d4057033e9513e8bda0))
* report climate and water heater as unknown until power is read ([#55](https://github.com/pantherale0/ha-samsungehs/issues/55)) ([7e148d7](https://github.com/pantherale0/ha-samsungehs/commit/7e148d7ef79cd34ccbc79aee1b61d5ae1556fb4c))
* send entity writes as NASA requests so indoor units ACK them ([#47](https://github.com/pantherale0/ha-samsungehs/issues/47)) ([b483976](https://github.com/pantherale0/ha-samsungehs/commit/b483976f09b745f13400f518b4193ce04b5907a2))

## [1.3.1](https://github.com/pantherale0/ha-samsungehs/compare/v1.3.0...v1.3.1) (2026-10-26)


### Features

* add 3-way valve, defrost, DHW tank temperature and thermo on entities ([#26](https://github.com/pantherale0/ha-samsungehs/issues/26)) ([2948a2f](https://github.com/pantherale0/ha-samsungehs/commit/2948a2ffd80335035e394e0735d17b7008a80c38))
* add diagnostic sensors for operation and defrost status ([#35](https://github.com/pantherale0/ha-samsungehs/issues/35)) ([4fc79aa](https://github.com/pantherale0/ha-samsungehs/commit/4fc79aa5c3e03bf147397b395d1aaf9e35ee3941))
* add diagnostics support and tests for Samsung EHS integration ([#31](https://github.com/pantherale0/ha-samsungehs/issues/31)) ([ff3550a](https://github.com/pantherale0/ha-samsungehs/commit/ff3550a37d65e751d77531a616ac7d19d889aa09))
* add FSV 3083 booster heater capacity number entity ([#27](https://github.com/pantherale0/ha-samsungehs/issues/27)) ([adac7f7](https://github.com/pantherale0/ha-samsungehs/commit/adac7f7dd59ff2ee826b9e2622ba2b0352dab42d))
* Add FSV entity support and improve temperature control logic ([#11](https://github.com/pantherale0/ha-samsungehs/issues/11)) ([2d5b80d](https://github.com/pantherale0/ha-samsungehs/commit/2d5b80dd0e56587969ad8e4290d68f4660af9493))
* external room temperature service ([#25](https://github.com/pantherale0/ha-samsungehs/issues/25)) ([6ed80aa](https://github.com/pantherale0/ha-samsungehs/commit/6ed80aa851b97fc70debd31879d8c45401a8a9ee))
* implement Conventional Commits validation and release automation ([65b4138](https://github.com/pantherale0/ha-samsungehs/commit/65b4138cf9d164ffc49f543095cd3d910a3d7860))


### Bug Fixes

* ensure integration zip is included in release ([bbcaab6](https://github.com/pantherale0/ha-samsungehs/commit/bbcaab61ddb9f5cc82b3702851ecb867ed16be5d))
* read the water law target from 0x427F and add a water law offset sensor ([#17](https://github.com/pantherale0/ha-samsungehs/issues/17)) ([13ad29c](https://github.com/pantherale0/ha-samsungehs/commit/13ad29c708c0d739c27996ff0af1de0b2abbd379))
* requirements.txt to reduce vulnerabilities ([#14](https://github.com/pantherale0/ha-samsungehs/issues/14)) ([8fac5b7](https://github.com/pantherale0/ha-samsungehs/commit/8fac5b74acd532fa85c7b6b2a3e390ec84b2a897))
* update Home Assistant version to 2026.9.0 in hacs.json ([#32](https://github.com/pantherale0/ha-samsungehs/issues/32)) ([6e32983](https://github.com/pantherale0/ha-samsungehs/commit/6e3298329e4a0726add15b97b085060862658cfb))
* update pysamsungnasa to 3.0.1 ([#22](https://github.com/pantherale0/ha-samsungehs/issues/22)) ([8e771b9](https://github.com/pantherale0/ha-samsungehs/commit/8e771b93b165003ade18130e1c94e627e920f2ca))
* use FlowTemperature as the current temp for water_law_offset mode ([#34](https://github.com/pantherale0/ha-samsungehs/issues/34)) ([65d538b](https://github.com/pantherale0/ha-samsungehs/commit/65d538b671b87a162418a85f0f97a08267fcc175))
* validate the NASA address when adding a device ([#28](https://github.com/pantherale0/ha-samsungehs/issues/28)) ([3aad978](https://github.com/pantherale0/ha-samsungehs/commit/3aad9784d38078fbfbe1ff5c7c8e1e379b7ab067))


### Miscellaneous Chores

* release 1.3.1 ([#36](https://github.com/pantherale0/ha-samsungehs/issues/36)) ([fbfd44a](https://github.com/pantherale0/ha-samsungehs/commit/fbfd44a5bb630ba56d81f751de6909e536ac4fac))

## [1.3.0](https://github.com/pantherale0/ha-samsungehs/compare/v1.2.1...v1.3.0) (2026-10-26)


### Features

* add 3-way valve, defrost, DHW tank temperature and thermo on entities ([#26](https://github.com/pantherale0/ha-samsungehs/issues/26)) ([2948a2f](https://github.com/pantherale0/ha-samsungehs/commit/2948a2ffd80335035e394e0735d17b7008a80c38))
* add diagnostic sensors for operation and defrost status ([#35](https://github.com/pantherale0/ha-samsungehs/issues/35)) ([4fc79aa](https://github.com/pantherale0/ha-samsungehs/commit/4fc79aa5c3e03bf147397b395d1aaf9e35ee3941))
* add diagnostics support and tests for Samsung EHS integration ([#31](https://github.com/pantherale0/ha-samsungehs/issues/31)) ([ff3550a](https://github.com/pantherale0/ha-samsungehs/commit/ff3550a37d65e751d77531a616ac7d19d889aa09))
* add FSV 3083 booster heater capacity number entity ([#27](https://github.com/pantherale0/ha-samsungehs/issues/27)) ([adac7f7](https://github.com/pantherale0/ha-samsungehs/commit/adac7f7dd59ff2ee826b9e2622ba2b0352dab42d))
* external room temperature service ([#25](https://github.com/pantherale0/ha-samsungehs/issues/25)) ([6ed80aa](https://github.com/pantherale0/ha-samsungehs/commit/6ed80aa851b97fc70debd31879d8c45401a8a9ee))


### Bug Fixes

* update Home Assistant version to 2026.9.0 in hacs.json ([#32](https://github.com/pantherale0/ha-samsungehs/issues/32)) ([6e32983](https://github.com/pantherale0/ha-samsungehs/commit/6e3298329e4a0726add15b97b085060862658cfb))
* update pysamsungnasa to 3.0.1 ([#22](https://github.com/pantherale0/ha-samsungehs/issues/22)) ([8e771b9](https://github.com/pantherale0/ha-samsungehs/commit/8e771b93b165003ade18130e1c94e627e920f2ca))
* use FlowTemperature as the current temp for water_law_offset mode ([#34](https://github.com/pantherale0/ha-samsungehs/issues/34)) ([65d538b](https://github.com/pantherale0/ha-samsungehs/commit/65d538b671b87a162418a85f0f97a08267fcc175))
* validate the NASA address when adding a device ([#28](https://github.com/pantherale0/ha-samsungehs/issues/28)) ([3aad978](https://github.com/pantherale0/ha-samsungehs/commit/3aad9784d38078fbfbe1ff5c7c8e1e379b7ab067))

## [1.2.1](https://github.com/pantherale0/ha-samsungehs/compare/v1.2.0...v1.2.1) (2026-10-24)


### Bug Fixes

* read the water law target from 0x427F and add a water law offset sensor ([#17](https://github.com/pantherale0/ha-samsungehs/issues/17)) ([13ad29c](https://github.com/pantherale0/ha-samsungehs/commit/13ad29c708c0d739c27996ff0af1de0b2abbd379))
* requirements.txt to reduce vulnerabilities ([#14](https://github.com/pantherale0/ha-samsungehs/issues/14)) ([8fac5b7](https://github.com/pantherale0/ha-samsungehs/commit/8fac5b74acd532fa85c7b6b2a3e390ec84b2a897))

## [1.2.0](https://github.com/pantherale0/ha-samsungehs/compare/v1.1.1...v1.2.0) (2026-10-22)


### Features

* Add FSV entity support and improve temperature control logic ([#11](https://github.com/pantherale0/ha-samsungehs/issues/11)) ([2d5b80d](https://github.com/pantherale0/ha-samsungehs/commit/2d5b80dd0e56587969ad8e4290d68f4660af9493))

## [1.1.1](https://github.com/pantherale0/ha-samsungehs/compare/v1.1.0...v1.1.1) (2026-10-11)


### Bug Fixes

* ensure integration zip is included in release ([bbcaab6](https://github.com/pantherale0/ha-samsungehs/commit/bbcaab61ddb9f5cc82b3702851ecb867ed16be5d))

## [1.1.0](https://github.com/pantherale0/ha-samsungehs/compare/v1.0.0...v1.1.0) (2026-10-11)


### Features

* implement Conventional Commits validation and release automation ([65b4138](https://github.com/pantherale0/ha-samsungehs/commit/65b4138cf9d164ffc49f543095cd3d910a3d7860))
