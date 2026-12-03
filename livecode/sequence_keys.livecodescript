script "SequenceKeys"
######################################################################################
## SEQUENCE KEYS  (LIB_GIF, tube f1-03): the Sequence Launcher's front script.
## While a sequence runs it sees every key and click first:
##   Escape in any window but the launcher's = "next" (it never reaches the game, so no pause)
##   everything else is written to the item's input log and passed on unchanged.
## The launcher puts it in front when a sequence starts and takes it out when it ends.
######################################################################################

function SK.Live
   local tLive, tErr
   if there is not a stack "SequenceLauncher" then return false
   put false into tLive
   try
      put value("SQ.Running()", stack "SequenceLauncher") into tLive
   catch tErr
      put false into tLive
   end try
   return tLive is true
end SK.Live

-- keys and clicks in the launcher's own window are the launcher's, never logged
function SK.InLauncher
   return the short name of the topStack is "SequenceLauncher"
end SK.InLauncher

-- Escape = next in every window while a sequence runs (palettes never become the topStack)
on rawKeyDown pKey
   if SK.Live() then
      if pKey is 65307 then
         send "SQ.Next" to stack "SequenceLauncher" in 0 milliseconds
         exit rawKeyDown
      end if
      if not SK.InLauncher() then send "SQ.Input" && quote & "key down" && pKey & quote to stack "SequenceLauncher"
   end if
   pass rawKeyDown
end rawKeyDown

on rawKeyUp pKey
   if SK.Live() and not SK.InLauncher() and pKey is not 65307 then
      send "SQ.Input" && quote & "key up" && pKey & quote to stack "SequenceLauncher"
   end if
   pass rawKeyUp
end rawKeyUp

on mouseDown pButton
   if SK.Live() and not SK.InLauncher() then
      send "SQ.Input" && quote & "click" && pButton && item 1 of the mouseLoc & "," & item 2 of the mouseLoc && the short name of the topStack & quote to stack "SequenceLauncher"
   end if
   pass mouseDown
end mouseDown

on mouseUp pButton
   if SK.Live() and not SK.InLauncher() then
      send "SQ.Input" && quote & "release" && pButton && item 1 of the mouseLoc & "," & item 2 of the mouseLoc & quote to stack "SequenceLauncher"
   end if
   pass mouseUp
end mouseUp
