cd /tmp/ppsspp/build
D=$(grep '^CXX_DEFINES' CMakeFiles/PPSSPPHeadless.dir/flags.make | sed 's/^CXX_DEFINES = //'); I=$(grep '^CXX_INCLUDES' CMakeFiles/PPSSPPHeadless.dir/flags.make | sed 's/^CXX_INCLUDES = //'); F=$(grep '^CXX_FLAGS' CMakeFiles/PPSSPPHeadless.dir/flags.make | sed 's/^CXX_FLAGS = //')
eval "c++ $D $I $F -c ../headless/HeadlessHD.cpp -o /tmp/w/emuhd/Headless.o" 2>&1 | grep -E "error"
eval "c++ $D $I $F -c ../headless/SDLHeadlessHostHD.cpp -o /tmp/w/emuhd/SDLHost.o" 2>&1 | grep -E "error"
DC=$(grep '^CXX_DEFINES' CMakeFiles/Core.dir/flags.make | sed 's/^CXX_DEFINES = //'); IC=$(grep '^CXX_INCLUDES' CMakeFiles/Core.dir/flags.make | sed 's/^CXX_INCLUDES = //'); FC=$(grep '^CXX_FLAGS' CMakeFiles/Core.dir/flags.make | sed 's/^CXX_FLAGS = //')
eval "c++ $DC $IC $FC -c ../Core/HLE/sceDisplayHD.cpp -o /tmp/w/emuhd/sceDisplay.o" 2>&1 | grep -E "error"
L=$(sed "s#CMakeFiles/PPSSPPHeadless.dir/headless/Headless.cpp.o#/tmp/w/emuhd/Headless.o /tmp/w/emuhd/sceDisplay.o#; s#CMakeFiles/PPSSPPHeadless.dir/headless/SDLHeadlessHost.cpp.o#/tmp/w/emuhd/SDLHost.o#; s#-o PPSSPPHeadless #-o PPSSPPHeadlessHD #" CMakeFiles/PPSSPPHeadless.dir/link.txt); eval "$L" 2>&1 | grep -v "warning\|os_tmpname" | head -5; ls -la PPSSPPHeadlessHD
