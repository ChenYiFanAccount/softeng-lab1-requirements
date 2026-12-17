Command line used to find this crash:

/root/afl-build/AFLplusplus-5.03c/afl-fuzz -i /mnt/d/NJU/softengineering/exp4/test/fuzz/seeds -o /root/afl-out-s8-run2 -V 30 -z -m none -t 5000 -- /mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse

If you can't reproduce a bug outside of afl-fuzz, be sure to set the same
memory limit. The limit used for this fuzzing session was 0 B.

Need a tool to minimize test cases before investigating the crashes or sending
them to a vendor? Check out the afl-tmin that comes with the fuzzer!

Found any cool bugs in open-source tools using afl-fuzz? If yes, please post
to https://github.com/AFLplusplus/AFLplusplus/issues/286 once the issues
 are fixed :)

