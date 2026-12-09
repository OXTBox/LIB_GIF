script "RunnerKeys"
######################################################################################
## RUNNER KEYS  (LIB_GIF, tube f1-03): the Sequential Runner's front script.
## While a run runs it sees every key and click first:
##   Escape = next, F11 = record / pause, F12 = end the recording (keys from the user keybinds; they never
##   reach the game, so no pause); everything else goes into the recording's input log (only while a
##   recording is on) and is passed on unchanged.
## The runner puts it in front when a run starts and takes it out when it ends.
## raylib examples (tube k1-03): their window reads its own keys, so none of the above reaches us there.
## Instead it steps into every example's xtExDraw: the example draws first, then the runner (SQ.ExFrame)
## asks raylib for F11 / F12 and hands the frame to the bridge's GIF maker, before the example's EndDrawing.
######################################################################################

local sExInside    -- true while the example's own xtExDraw runs (its call comes back through here)

on xtExDraw
   local tErr
   if sExInside is true or not SK.Live() then pass xtExDraw
   put true into sExInside
   try
      dispatch "xtExDraw" to the target
   catch tErr
      put false into sExInside
      throw tErr
   end try
   put false into sExInside
   try
      send "SQ.ExFrame" to stack "SequentialRunner"
   catch tErr
   end try
end xtExDraw

function SK.Live
   local tLive, tErr
   if there is not a stack "SequentialRunner" then return false
   put false into tLive
   try
      put value("SQ.Running()", stack "SequentialRunner") into tLive
   catch tErr
      put false into tLive
   end try
   return tLive is true
end SK.Live

-- keys and clicks in the runner's own window are the runner's, never logged
function SK.InRunner
   return the short name of the topStack is "SequentialRunner"
end SK.InRunner

-- the runner's keys (record, end_recording, next) in every window while a run goes: never logged and never
-- passed on, so the game does not see them (no pause on Escape). Which key is which: the runner asks the
-- user keybinds (SequentialRunner_keybinds.txt); palettes never become the topStack
function SK.Action pKey
   local tAct, tErr
   try
      put value("SQ.KeyAction(" & pKey & ")", stack "SequentialRunner") into tAct
   catch tErr
      if pKey is 65307 then put "next" into tAct
   end try
   return tAct
end SK.Action

on rawKeyDown pKey
   if SK.Live() then
      switch SK.Action(pKey)
         case "next"
            send "SQ.Next" to stack "SequentialRunner" in 0 milliseconds
            exit rawKeyDown
         case "record"
            send "SQ.RecToggle" to stack "SequentialRunner" in 0 milliseconds
            exit rawKeyDown
         case "end_recording"
            send "SQ.RecEnd" to stack "SequentialRunner" in 0 milliseconds
            exit rawKeyDown
      end switch
      if not SK.InRunner() then send "SQ.Input" && quote & "key down" && pKey & quote to stack "SequentialRunner"
   end if
   pass rawKeyDown
end rawKeyDown

on rawKeyUp pKey
   if SK.Live() and not SK.InRunner() and SK.Action(pKey) is empty then
      send "SQ.Input" && quote & "key up" && pKey & quote to stack "SequentialRunner"
   end if
   pass rawKeyUp
end rawKeyUp

on mouseDown pButton
   if SK.Live() and not SK.InRunner() then
      send "SQ.Input" && quote & "click" && pButton && item 1 of the mouseLoc & "," & item 2 of the mouseLoc && the short name of the topStack & quote to stack "SequentialRunner"
   end if
   pass mouseDown
end mouseDown

on mouseUp pButton
   if SK.Live() and not SK.InRunner() then
      send "SQ.Input" && quote & "release" && pButton && item 1 of the mouseLoc & "," & item 2 of the mouseLoc & quote to stack "SequentialRunner"
   end if
   pass mouseUp
end mouseUp
