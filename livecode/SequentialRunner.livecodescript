script "SequentialRunner"
######################################################################################
## SEQUENTIAL RUNNER  (LIB_GIF, tube f1-03, Opus 3 Dec 2026)
## Go through many games, raylib examples and tool stacks one after another, quickly:
##   left  = everything there is (games, tool cards, tool stacks, raylib examples), a filter above
##   right = the order: Escape closes the one running and opens the next
## Add to the right: double-click, Return or Right arrow (on the left list).
## Right-click the left list: Move to right list / Show the file in Explorer / Move the whole list
## to the other side. Right-click the right list: Remove / Move up / Move down / Clear the list.
## Delete, Backspace or Left arrow on the right list takes the line away.
## Start (or Return on the right list) runs from the line picked there (or the first).
##
## While an item runs, every key and click in its windows is written to
##   LIB_GIF/RUNNER_LOGS/<date>_<time>/NN_<name>.txt   (one file an item; git-ignored, stays here)
## by the front script runner_keys.livecodescript. A raylib example draws in its own raylib window,
## which reads the keyboard itself: its keys are not seen (the log says so). Escape in a raylib
## window stops the example; the runner sees its window close and goes on.
## Quit (the Game Player's ... menu) or a close box on a game or tool window ENDS THE RUN (f1-17):
## only Escape means next. Start then goes on from the line after the one closed.
##
## Games and tool cards open through LIB_DEV/livecode/game_launch.livecodescript (GL.Open, as the
## Game_Player app does), so in a run Escape means "next", not pause.
## The order is kept in LIB_GIF/RUNNER_LOGS/ORDER.txt between runs.
##
## RECORDING (tube k1-02): keys from SequentialRunner_keybinds.txt through LIB_INPUT's user keybinds (the
## person's own copy: Documents/Data/Keybinds/SequentialRunner_keybinds.txt). Defaults:
##   F11  record: off -> on (a new recording, NN_<name>_01, _02 ...) -> paused -> on (the same one) ...
##   F12  end the recording now; the game keeps going (the next F11 starts the next recording)
##   Escape  next (fixed); Escape, Quit, a close box or closing the runner also end a recording that is on
## While a recording is on (not paused): every key and click goes into NN_<name>_NN.txt, and the game's card
## is saved as a picture 10 times a second (NN_<name>_NN_frames/); at the end ffmpeg (Windows) makes
## NN_<name>_NN.gif from them in the background and removes the frames. NN_<name>.txt keeps the item's notes.
## raylib examples (tube k1-03) draw in their own window, which reads the keyboard itself: the runner's front
## script steps into every example's xtExDraw (each frame, after the example drew, before EndDrawing), asks
## raylib for the record / end_recording keys (their raylib numbers from the same keybinds file) and hands the
## frame to the bridge's GIF maker (xt3d_GifBegin / GifFrame / GifEnd, msf_gif in C, round 12): the GIF is
## written by the bridge, no frames folder, no ffmpeg. A red REC mark is drawn after the picture (never in
## the GIF). While an example runs, the run's folder is the current folder, so raylib's own F12 screenshot
## (on in our raylib build) should land there too (raylib saves into the folder current when its window
## opened; TO CONFIRM in a real run): it is renamed NN_<name>_screenshotNNN.png. Keys typed in a raylib
## window are still not in the input logs.
######################################################################################

constant kW = 900
constant kH = 600
constant kKeysRel = "LIB_GIF/livecode/runner_keys.livecodescript"
constant kLaunchRel = "LIB_DEV/livecode/game_launch.livecodescript"
constant kGamesRel = "LIB_GAMES/Vibecode3D_Games"
constant kExamplesRel = "xt3D_Raylib_Livecode_Bridge/examples_xt"
constant kRecipesRel = "LIB_GIF/recipes"
constant kLogsRel = "LIB_GIF/RUNNER_LOGS"
constant kKeybindsLib = "LIB_INPUT/livecode/lib_user_keybinds.livecodescript"
constant kKeybindsFile = "LIB_GIF/livecode/SequentialRunner_keybinds.txt"
constant kGrabMS = 100          -- 10 pictures a second while recording
constant kGrabW = 480           -- picture width (height keeps the window's shape)
-- examples with no EndDrawing (rlgl calls + SwapScreenBuffer): the REC mark would wait in raylib's batch and
-- land in the next frame's picture, so they get no mark (recording works the same)
constant kExNoMark = "rlgl_standalone"

local sAll         -- every item: kind TAB name TAB path (projects-relative), one a line
local sShown       -- the lines of sAll that pass the filter, in the left list's order
local sOrder       -- the right list: lines of sAll
local sRunning     -- true while a run runs
local sAt          -- the line of sOrder running now
local sNow         -- the running item: kind TAB name TAB path
local sWindow      -- the stack the running item lives in
local sSawWindow   -- an example: its raylib window was seen open
local sRunDir      -- this run's log folder
local sLog         -- this item's log lines
local sStartMS     -- when this item started
local sPollMsg     -- the pending SQ.Poll
local sHadToShow   -- true when the runner had to show the item's window (it was hidden)
local sBusy        -- true while moving to the next item
local sKeysIn      -- true while the front script is in
local sOpenBefore  -- the stacks open when the run started: never closed by the runner
local sRec         -- the recording: "off", "on" or "paused"
local sRecN        -- recordings made in this item so far
local sRecLog      -- the current recording's input lines
local sRecDir      -- the current recording's frames folder
local sRecFrames   -- frames saved in the current recording
local sGrabMsg     -- the pending SQ.Grab
local sRecOnMS     -- milliseconds the current recording has been on (not paused): the GIF's real speed
local sRecSince    -- when it was last switched on
local sKeysApp     -- "SequentialRunner" once the user keybinds are loaded, else empty (fixed keys)
local sEngineBefore -- the Vibecode3D engine library was in use before the run (else it goes after each game)
local sExKeys      -- an example's keys: action TAB raylib key number TAB modifiers (C, A, S), one a line
local sExGif       -- true while the bridge's GIF maker holds a recording of an example
local sExLastMS    -- when the bridge took the last picture
local sExFolderWas -- the current folder before an example started (put back after it)
local sExMissed    -- pictures the bridge skipped in this recording (the window changed size)

-------------------------------------------------------------------- open / close
-- (only this stack's own messages reach this script: the items open as stacks of their own)
on preOpenStack
   SQ.Build
   SQ.LoadAll
   SQ.LoadOrder
   SQ.Filter
   SQ.ShowOrder
   SQ.Bar the number of lines of sAll && "items. Double-click, Return or Right arrow adds to the order; Start runs it; Escape goes to the next."
end preOpenStack

on closeStackRequest
   SQ.StopAll
   set the destroyStack of stack "SequentialRunner" to true
   pass closeStackRequest
end closeStackRequest

on closeStack
   SQ.StopAll
   SQ.KeysOff
   pass closeStack
end closeStack

-- the projects folder: the nearest folder above this stack that holds LIB_GIF and LIB_DEV
function SQ.Projects
   local tPath
   put the effective filename of stack "SequentialRunner" into tPath
   replace "\" with "/" in tPath
   set the itemDel to "/"
   repeat while the number of items of tPath > 1
      delete item -1 of tPath
      if there is a folder (tPath & "/LIB_GIF") and there is a folder (tPath & "/LIB_DEV") then return tPath
   end repeat
   return "//wsl$/Ubuntu/home/igame3d/projects"
end SQ.Projects

-------------------------------------------------------------------- the window
-- colours first, then the controls (template colours before create, LIB_ALPHA)
command SQ.Build
   local tL, tR, tTop
   set the title of stack "SequentialRunner" to "FOR OWNER | Sequential Runner | Escape = next"
   set the backgroundColor of stack "SequentialRunner" to "24,24,28"
   if there is a field "All" then exit SQ.Build
   lock screen
   set the rect of stack "SequentialRunner" to 200, 32, 200 + kW, 32 + kH
   set the resizable of stack "SequentialRunner" to false
   reset the templateField
   reset the templateButton
   set the backgroundColor of the templateField to "34,34,40"
   set the foregroundColor of the templateField to "225,225,225"
   set the borderColor of the templateField to "80,80,96"
   set the hiliteColor of the templateField to "60,110,170"
   set the textFont of the templateField to "Segoe UI"
   set the textSize of the templateField to 13
   set the backgroundColor of the templateButton to "48,70,96"
   set the foregroundColor of the templateButton to "255,255,255"
   set the borderColor of the templateButton to "90,120,150"
   set the textFont of the templateButton to "Segoe UI"
   set the textSize of the templateButton to 13
   put 10 into tL
   put kW div 2 + 5 into tR
   put 36 into tTop
   -- headings
   create field "AllHead"
   set the rect of it to tL, 6, tR - 20, 30
   SQ.Label it, "Everything (type to filter)"
   create field "OrderHead"
   set the rect of it to tR, 6, kW - 10, 30
   SQ.Label it, "The order (Escape goes to the next)"
   -- the filter
   create field "Filter"
   set the rect of it to tL, tTop, tR - 20, tTop + 24
   set the traversalOn of it to true
   set the lockText of it to false
   -- the lists
   create field "All"
   set the rect of it to tL, tTop + 30, tR - 20, kH - 70
   SQ.List it
   create field "Order"
   set the rect of it to tR, tTop, kW - 10, kH - 70
   SQ.List it
   -- buttons
   create button "Start"
   set the rect of it to tR, kH - 62, tR + 120, kH - 36
   create button "Stop"
   set the rect of it to tR + 130, kH - 62, tR + 250, kH - 36
   create button "Clear"
   set the rect of it to kW - 130, kH - 62, kW - 10, kH - 36
   -- the menus: hidden popups, opened on mouseUp from the lists (the lists are the triggers)
   create button "AllMenu"
   set the style of it to "popup"
   set the visible of it to false
   set the text of it to "Move to right list" & return & "Show the file in Explorer" & return & "Move the whole list to the other side"
   create button "OrderMenu"
   set the style of it to "popup"
   set the visible of it to false
   set the text of it to "Remove" & return & "Move up" & return & "Move down" & return & "-" & return & "Clear the list"
   -- the status line
   create field "Bar"
   set the rect of it to tL, kH - 28, kW - 10, kH - 6
   SQ.Label it, empty
   set the foregroundColor of it to "140,220,160"
   reset the templateField
   reset the templateButton
   unlock screen
end SQ.Build

command SQ.Label pField, pText
   set the lockText of pField to true
   set the traversalOn of pField to false
   set the showBorder of pField to false
   set the opaque of pField to false
   set the textColor of pField to "170,200,255"
   put pText into pField
end SQ.Label

command SQ.List pField
   set the listBehavior of pField to true
   set the lockText of pField to true
   set the traversalOn of pField to true
   set the vScrollbar of pField to true
   set the dontWrap of pField to true
   set the threeD of pField to false
end SQ.List

command SQ.Bar pText
   if there is a field "Bar" of stack "SequentialRunner" then put pText into field "Bar" of stack "SequentialRunner"
end SQ.Bar

-------------------------------------------------------------------- what there is
-- kind TAB name TAB path: game, card (a tool on the Vibecode3D engine), stack (a tool stack), example
command SQ.LoadAll
   local tP, tOut, tFile, tName, tText, tLine, tKind, tPath, tCat, tFolder
   put SQ.Projects() into tP
   -- games
   repeat for each line tFile in SQ.FilesIn(tP & "/" & kGamesRel)
      if tFile begins with "Vibecode3D_Play_" and tFile ends with ".livecodescript" then
         put char 17 to -16 of tFile into tName
         put "game" & tab & tName & tab & kGamesRel & "/" & tFile & return after tOut
      end if
   end repeat
   -- our tools (LIB_GIF/recipes: file: = a card on the engine, stack: = a stack)
   repeat for each line tFile in SQ.FilesIn(tP & "/" & kRecipesRel)
      if not (tFile ends with ".txt") or tFile is "TOOLS.txt" then next repeat
      put SQ.Read(tP & "/" & kRecipesRel & "/" & tFile) into tText
      repeat for each line tLine in tText
         if word 1 of tLine is "file:" then
            put word 2 to -1 of tLine into tPath
            set the itemDel to "/"
            put char 17 to -16 of item -1 of tPath into tName
            set the itemDel to ","
            put "card" & tab & tName & tab & tPath & return after tOut
         else if word 1 of tLine is "stack:" then
            put word 2 to -1 of tLine into tPath
            put "stack" & tab & char 1 to -5 of tFile & tab & tPath & return after tOut
         end if
      end repeat
   end repeat
   -- raylib examples, by category folder
   repeat for each line tCat in SQ.FoldersIn(tP & "/" & kExamplesRel)
      if tCat begins with "_" or tCat begins with "." or tCat is among the items of "build,reference,resources" then next repeat
      put tP & "/" & kExamplesRel & "/" & tCat into tFolder
      repeat for each line tFile in SQ.FilesIn(tFolder)
         if tFile ends with ".livecodescript" then
            put "example" & tab & char 1 to -16 of tFile & tab & kExamplesRel & "/" & tCat & "/" & tFile & return after tOut
         end if
      end repeat
   end repeat
   delete the last char of tOut
   put tOut into sAll
end SQ.LoadAll

function SQ.FilesIn pFolder
   local tWas, tList
   if there is not a folder pFolder then return empty
   put the defaultFolder into tWas
   set the defaultFolder to pFolder
   put the files into tList
   set the defaultFolder to tWas
   sort lines of tList ascending
   return tList
end SQ.FilesIn

function SQ.FoldersIn pFolder
   local tWas, tList
   if there is not a folder pFolder then return empty
   put the defaultFolder into tWas
   set the defaultFolder to pFolder
   put the folders into tList
   set the defaultFolder to tWas
   sort lines of tList ascending
   return tList
end SQ.FoldersIn

function SQ.Read pPath
   local tText
   if there is not a file pPath then return empty
   put textDecode(URL ("binfile:" & pPath), "UTF-8") into tText
   replace numToChar(13) & numToChar(10) with return in tText
   replace numToChar(13) with return in tText
   return tText
end SQ.Read

-- "kind: name" for a list
function SQ.Shown pLines
   local tLine, tOut
   set the itemDel to tab
   repeat for each line tLine in pLines
      put item 1 of tLine & ":  " & item 2 of tLine & return after tOut
   end repeat
   set the itemDel to ","
   delete the last char of tOut
   return tOut
end SQ.Shown

command SQ.Filter
   local tWords, tLine, tOut, tOk, tW
   put word 1 to -1 of field "Filter" of stack "SequentialRunner" into tWords
   repeat for each line tLine in sAll
      put true into tOk
      repeat for each word tW in tWords
         if not (tLine contains tW) then
            put false into tOk
            exit repeat
         end if
      end repeat
      if tOk then put tLine & return after tOut
   end repeat
   delete the last char of tOut
   put tOut into sShown
   put SQ.Shown(sShown) into field "All" of stack "SequentialRunner"
   put "Everything:" && the number of lines of sShown && \
         "of" && the number of lines of sAll && "(type to filter)" into field "AllHead" of stack "SequentialRunner"
end SQ.Filter

on textChanged
   if the short name of the target is "Filter" then SQ.Filter
   pass textChanged
end textChanged

command SQ.ShowOrder
   put SQ.Shown(sOrder) into field "Order" of stack "SequentialRunner"
   put "The order:" && the number of lines of sOrder && "(Escape goes to the next)" into field "OrderHead" of stack "SequentialRunner"
   if sRunning is true and sAt is a number then set the hilitedLine of field "Order" of stack "SequentialRunner" to sAt
end SQ.ShowOrder

-------------------------------------------------------------------- the order
command SQ.Add pLines
   local tLine
   if sOrder is not empty and the last char of sOrder is not return then put return after sOrder
   repeat for each line tLine in pLines
      if tLine is not empty then put tLine & return after sOrder
   end repeat
   if the last char of sOrder is return then delete the last char of sOrder
   SQ.ShowOrder
   SQ.SaveOrder
   SQ.Bar "In the order:" && the number of lines of sOrder
end SQ.Add

command SQ.AddPicked
   local tN, tOut
   repeat for each item tN in the hilitedLines of field "All" of stack "SequentialRunner"
      put line tN of sShown & return after tOut
   end repeat
   SQ.Add tOut
end SQ.AddPicked

command SQ.RemovePicked
   local tN
   put the hilitedLine of field "Order" of stack "SequentialRunner" into tN
   if tN is not a number then exit SQ.RemovePicked
   delete line tN of sOrder
   SQ.ShowOrder
   if tN > the number of lines of sOrder then put the number of lines of sOrder into tN
   if tN > 0 then set the hilitedLine of field "Order" of stack "SequentialRunner" to tN
   SQ.SaveOrder
end SQ.RemovePicked

command SQ.MovePicked pBy
   local tN, tTo, tLine
   put the hilitedLine of field "Order" of stack "SequentialRunner" into tN
   if tN is not a number then exit SQ.MovePicked
   put tN + pBy into tTo
   if tTo < 1 or tTo > the number of lines of sOrder then exit SQ.MovePicked
   put line tN of sOrder into tLine
   put line tTo of sOrder into line tN of sOrder
   put tLine into line tTo of sOrder
   SQ.ShowOrder
   set the hilitedLine of field "Order" of stack "SequentialRunner" to tTo
   SQ.SaveOrder
end SQ.MovePicked

command SQ.SaveOrder
   local tP
   put SQ.Projects() & "/" & kLogsRel into tP
   if there is not a folder tP then create folder tP
   put textEncode(sOrder, "UTF-8") into URL ("binfile:" & tP & "/ORDER.txt")
end SQ.SaveOrder

command SQ.LoadOrder
   local tLine, tOut
   -- only lines that are still there (a game may have gone)
   repeat for each line tLine in SQ.Read(SQ.Projects() & "/" & kLogsRel & "/ORDER.txt")
      if tLine is among the lines of sAll then put tLine & return after tOut
   end repeat
   delete the last char of tOut
   put tOut into sOrder
end SQ.LoadOrder

-------------------------------------------------------------------- mouse and keys on the window
-- a popup menu's text: white in OXT-Beyond, black in LiveCode (owner, 12 Dec 2026; its background is not ours).
-- Asked just before every popup command, so a built app gets the colour of the engine it runs in.
function SQ.MenuInk
   local tErr
   try
      if the version contains "Beyond" then return "255,255,255"
   catch tErr
      -- the Python window has no "the version"
   end try
   return "0,0,0"
end SQ.MenuInk

on mouseUp pButton
   local tName
   put the short name of the target into tName
   if pButton is 3 and tName is "All" then
      set the foregroundColor of button "AllMenu" of stack "SequentialRunner" to SQ.MenuInk()
      popup button "AllMenu" of stack "SequentialRunner"
      exit mouseUp
   end if
   if pButton is 3 and tName is "Order" then
      set the foregroundColor of button "OrderMenu" of stack "SequentialRunner" to SQ.MenuInk()
      popup button "OrderMenu" of stack "SequentialRunner"
      exit mouseUp
   end if
   if pButton is not 1 then pass mouseUp
   switch tName
      case "Start"
         SQ.Start
         break
      case "Stop"
         SQ.StopAll
         SQ.Bar "Stopped."
         break
      case "Clear"
         put empty into sOrder
         SQ.ShowOrder
         SQ.SaveOrder
         break
   end switch
   pass mouseUp
end mouseUp

on mouseDoubleUp pButton
   if pButton is 1 and the short name of the target is "All" then SQ.AddPicked
   if pButton is 1 and the short name of the target is "Order" then SQ.Start
   pass mouseDoubleUp
end mouseDoubleUp

on menuPick pItem
   switch pItem
      case "Move to right list"
         SQ.AddPicked
         break
      case "Show the file in Explorer"
         SQ.Explore
         break
      case "Move the whole list to the other side"
         SQ.Add sShown
         break
      case "Remove"
         SQ.RemovePicked
         break
      case "Move up"
         SQ.MovePicked -1
         break
      case "Move down"
         SQ.MovePicked 1
         break
      case "Clear the list"
         put empty into sOrder
         SQ.ShowOrder
         SQ.SaveOrder
         break
      default
         pass menuPick
   end switch
end menuPick

on rawKeyDown pKey
   local tName
   if the short name of the topStack is not "SequentialRunner" then pass rawKeyDown
   put the short name of the focusedObject into tName
   if tName is "All" and (pKey is 65293 or pKey is 65421 or pKey is 65363) then
      SQ.AddPicked                                 -- Return, Enter, Right arrow
      exit rawKeyDown
   end if
   if tName is "Order" and (pKey is 65535 or pKey is 65288 or pKey is 65361) then
      SQ.RemovePicked                              -- Delete, Backspace, Left arrow
      exit rawKeyDown
   end if
   if tName is "Order" and (pKey is 65293 or pKey is 65421) then
      SQ.Start
      exit rawKeyDown
   end if
   pass rawKeyDown
end rawKeyDown

command SQ.Explore
   local tN, tPath
   put the hilitedLine of field "All" of stack "SequentialRunner" into tN
   if tN is not a number then exit SQ.Explore
   set the itemDel to tab
   put SQ.Projects() & "/" & item 3 of line tN of sShown into tPath
   set the itemDel to ","
   if the platform is not "Win32" then
      SQ.Bar tPath
      exit SQ.Explore
   end if
   replace "/" with "\" in tPath
   get SQ.StartWin("explorer.exe /select," & quote & tPath & quote)
end SQ.Explore

-- start a Windows program in the background; returns what open process said (empty = started).
-- The current folder must be a Windows one while it starts: with a game's \\wsl folder current,
-- cmd.exe never ran (owner's first F-key run, 3 Dec: 94 recordings, no GIF). It is put back after.
function SQ.StartWin pCmd
   local tWas, tWhy
   put the defaultFolder into tWas
   set the defaultFolder to specialFolderPath("temporary")
   set the hideConsoleWindows to true
   open process pCmd for neither              -- never waits: the game keeps going
   put the result into tWhy
   set the defaultFolder to tWas
   return tWhy
end SQ.StartWin

-------------------------------------------------------------------- running a run
command SQ.Start
   local tN
   if sOrder is empty then
      SQ.Bar "The order is empty: add something from the left first."
      exit SQ.Start
   end if
   SQ.StopAll
   put the hilitedLine of field "Order" of stack "SequentialRunner" into tN
   if tN is not a number then put 1 into tN
   put SQ.Projects() & "/" & kLogsRel & "/" & SQ.Stamp() into sRunDir
   if there is not a folder (SQ.Projects() & "/" & kLogsRel) then create folder (SQ.Projects() & "/" & kLogsRel)
   create folder sRunDir
   put the openStacks into sOpenBefore
   put ("VibeEngineXt3d" is among the lines of the stacksInUse) into sEngineBefore
   put true into sRunning
   SQ.KeysOn
   SQ.RunLine tN
end SQ.Start

function SQ.Stamp
   local tD
   put the seconds into tD
   convert tD to dateItems
   return format("%04d-%02d-%02d_%02d%02d%02d", item 1 of tD, item 2 of tD, item 3 of tD, item 4 of tD, item 5 of tD, item 6 of tD)
end SQ.Stamp

command SQ.RunLine pN
   local tWhy
   if pN > the number of lines of sOrder then
      SQ.Finish
      exit SQ.RunLine
   end if
   put pN into sAt
   put line pN of sOrder into sNow
   SQ.ShowOrder
   put empty into sLog
   put "off" into sRec
   put 0 into sRecN
   put false into sSawWindow
   put the milliseconds into sStartMS
   set the itemDel to tab
   SQ.Bar pN & "/" & the number of lines of sOrder & ":" && item 1 of sNow && item 2 of sNow & "   (" & SQ.KeyWords("record") & ": record; Escape: next; Quit or close: end the run)"
   put SQ.Open(item 1 of sNow, item 2 of sNow, item 3 of sNow) into tWhy
   set the itemDel to ","
   if tWhy is not empty then
      SQ.Note "could not open:" && tWhy
      SQ.Bar "Could not open" && item 2 of sNow & ":" && tWhy && "- going on"
      send "SQ.Next" to stack "SequentialRunner" in 800 milliseconds
      exit SQ.RunLine
   end if
   SQ.Poll
end SQ.RunLine

-- opens one item; sWindow = the stack it lives in. Empty when it worked, else why.
function SQ.Open pKind, pName, pPath
   local tP, tFile, tWhy, tErr
   put SQ.Projects() into tP
   put tP & "/" & pPath into tFile
   if there is not a file tFile then return "no file" && pPath
   switch pKind
      case "game"
      case "card"
         try
            if not ("GameLaunch" is among the lines of the stacksInUse) then start using stack (tP & "/" & kLaunchRel)
         catch tErr
            return "game_launch did not load"
         end try
         put GL.Open(tP, pName, false) into tWhy
         if tWhy is not empty then return tWhy
         put "Play" && pName into sWindow
         break
      case "example"
         -- the run's folder is current while it runs: raylib takes its save folder from it when the window
         -- opens (its own F12 screenshot), and a file an example saves by a bare name lands there too
         put the defaultFolder into sExFolderWas
         set the defaultFolder to sRunDir
         -- it starts itself when it opens; already open (stopped with Esc): start it again
         if there is a stack pName and the mode of stack pName > 0 then
            go stack pName
            send "xtExStart" to stack pName
         else
            open stack tFile
         end if
         put pName into sWindow
         break
      default
         try
            open stack tFile
         catch tErr
            return "it did not open:" && line 1 of tErr
         end try
         if there is a stack tFile then put the short name of stack tFile into sWindow
         if sWindow is empty then put line 1 of the openStacks into sWindow
         SQ.ShowItem sWindow
   end switch
   return empty
end SQ.Open

-- a tool can open hidden: saved hidden (BitEditor, AUDIO: made with "create invisible stack") or script-only
-- (always loads hidden). "open stack" leaves it so: show it (k1-04)
command SQ.ShowItem pStack
   put false into sHadToShow
   if pStack is empty or there is not a stack pStack then exit SQ.ShowItem
   if the visible of stack pStack then exit SQ.ShowItem
   show stack pStack
   go stack pStack                               -- in front of the runner
   put true into sHadToShow
end SQ.ShowItem

-- 3 times a second: has the item gone by itself (Quit in a game, a window closed, a raylib window shut)?
command SQ.Poll
   local tGone, tClosed, tReady, tErr
   if sRunning is not true then exit SQ.Poll
   put false into tGone
   set the itemDel to tab
   if item 1 of sNow is "example" then
      try
         put xt3d_IsWindowReady() into tReady
      catch tErr
         put false into tReady
      end try
      if tReady is true then put true into sSawWindow
      if sSawWindow and tReady is not true then put true into tGone
      if not sSawWindow and the milliseconds - sStartMS > 15000 then
         put true into tGone                       -- its window never came up
      end if
   else
      -- a game or tool window gone = Quit in its ... menu or its close box: the whole run ends
      -- (only Escape means next)
      if sWindow is empty or there is not a stack sWindow then
         put true into tClosed
      else if the mode of stack sWindow is 0 then
         put true into tClosed
      else if item 1 of sNow is "stack" and not the visible of stack sWindow then
         put true into tClosed                     -- a close box that only hides (AUDIO)
      end if
   end if
   set the itemDel to ","
   if tClosed is true then
      SQ.Note "the window was closed (Quit or its close box): the run ends"
      SQ.EndRun
      exit SQ.Poll
   end if
   if tGone then
      SQ.Note "the item ended by itself"
      SQ.Next
      exit SQ.Poll
   end if
   send "SQ.Poll" to stack "SequentialRunner" in 300 milliseconds
   put the result into sPollMsg
end SQ.Poll

-- Escape (from the front script) or the item ended: close it, write its log, open the next
command SQ.Next
   if sRunning is not true or sBusy is true then exit SQ.Next
   put true into sBusy
   SQ.CloseNow
   put false into sBusy
   SQ.RunLine sAt + 1
end SQ.Next

command SQ.CloseNow
   local tErr
   if sPollMsg is not empty then cancel sPollMsg
   put empty into sPollMsg
   if sNow is empty then exit SQ.CloseNow
   SQ.RecEnd "the item closed"
   if sExFolderWas is not empty then SQ.ExShots   -- named (and noted) before the item's log is written
   SQ.WriteLog
   set the itemDel to tab
   try
      if sWindow is "SequentialRunner" or sWindow is among the lines of sOpenBefore then
         -- open before the run: it stays (hidden again if the runner showed it: a game's AUDIO)
         if sHadToShow is true and there is a stack sWindow then
            hide stack sWindow
         end if
      else if item 1 of sNow is "example" and there is a stack sWindow then
         send "xtExStop" to stack sWindow
         close stack sWindow
      else if sWindow is not empty and there is a stack sWindow then
         close stack sWindow
      end if
   catch tErr
   end try
   -- the engine library sees every stack's keys while in use: it goes again after a game
   try
      if (item 1 of sNow is "game" or item 1 of sNow is "card") and sEngineBefore is not true then
         if "VibeEngineXt3d" is among the lines of the stacksInUse then stop using stack "VibeEngineXt3d"
      end if
   catch tErr
   end try
   set the itemDel to ","
   if sExFolderWas is not empty then
      set the defaultFolder to sExFolderWas
      put empty into sExFolderWas
   end if
   put empty into sNow
   put empty into sWindow
   put false into sHadToShow
end SQ.CloseNow

command SQ.Finish
   SQ.CloseNow
   put false into sRunning
   SQ.KeysOff
   SQ.Bar "Done:" && the number of lines of sOrder && "items. Input logs in" && kLogsRel & "/" & SQ.LastPart(sRunDir)
   go stack "SequentialRunner"
end SQ.Finish

-- Quit or a close box during a run: log it, stop, and pick the next line so Start goes on from there
command SQ.EndRun
   local tAt, tName
   put sAt into tAt
   set the itemDel to tab
   put item 2 of sNow into tName
   set the itemDel to ","
   SQ.CloseNow
   put false into sRunning
   SQ.KeysOff
   if tAt is a number and tAt < the number of lines of sOrder then
      set the hilitedLine of field "Order" of stack "SequentialRunner" to tAt + 1
      SQ.Bar "Run stopped at" && tAt & "/" & the number of lines of sOrder & ":" && tName && "was closed. Start goes on from the next line."
   else
      SQ.Bar "Run stopped:" && tName && "was closed (the last item). Input logs in" && kLogsRel & "/" & SQ.LastPart(sRunDir)
   end if
   go stack "SequentialRunner"
end SQ.EndRun

command SQ.StopAll
   if sRunning is true then SQ.CloseNow
   put false into sRunning
   SQ.KeysOff
end SQ.StopAll

function SQ.LastPart pPath
   set the itemDel to "/"
   return item -1 of pPath
end SQ.LastPart

function SQ.Running
   return sRunning is true
end SQ.Running

function SQ.Window
   return sWindow
end SQ.Window

-------------------------------------------------------------------- the input log
-- from the front script: one line, ms since the item started
command SQ.Input pWhat
   if sRunning is not true or sNow is empty then exit SQ.Input
   if sRec is not "on" then exit SQ.Input         -- only while a recording is on (his word, k1-02)
   put (the milliseconds - sStartMS) & tab & pWhat & return after sRecLog
end SQ.Input

command SQ.Note pText
   put (the milliseconds - sStartMS) & tab & "# " & pText & return after sLog
end SQ.Note

command SQ.WriteLog
   local tHead, tFile
   if sRunDir is empty or sNow is empty then exit SQ.WriteLog
   set the itemDel to tab
   put "# " & item 1 of sNow & ":" && item 2 of sNow & return & "# file: " & item 3 of sNow & return & \
         "# " & SQ.Stamp() & ", " & round((the milliseconds - sStartMS) / 1000, 1) & " s" & return into tHead
   if item 1 of sNow is "example" then put "# a raylib window reads its own keys: they are not in this log (F11 / F12 are asked of raylib)" & return after tHead
   put "# recordings: " & sRecN & " (each: NN_name_NN.txt + .gif)" & return after tHead
   put "# ms" & tab & "what (key down/up = the rawKey code, click/release = button at x,y in the window)" & return after tHead
   put sRunDir & "/" & format("%02d", sAt) & "_" & item 2 of sNow & ".txt" into tFile
   set the itemDel to ","
   put textEncode(tHead & sLog, "UTF-8") into URL ("binfile:" & tFile)
end SQ.WriteLog

-------------------------------------------------------------------- the front script
command SQ.KeysOn
   local tPath
   if sKeysIn is true then exit SQ.KeysOn
   put SQ.Projects() & "/" & kKeysRel into tPath
   if there is not a stack "RunnerKeys" then
      if there is not a file tPath then exit SQ.KeysOn
      get the name of stack tPath
   end if
   insert the script of stack "RunnerKeys" into front
   put true into sKeysIn
   SQ.LoadKeys
   SQ.ExKeysLoad
end SQ.KeysOn

function SQ.KeysIn
   return sKeysIn is true
end SQ.KeysIn

command SQ.KeysOff
   local tErr
   if sKeysIn is not true then exit SQ.KeysOff
   try
      if there is a stack "RunnerKeys" then remove the script of stack "RunnerKeys" from front
   catch tErr
   end try
   put false into sKeysIn
end SQ.KeysOff

-------------------------------------------------------------------- keybinds (LIB_INPUT user keybinds)
-- loads the library from LIB_INPUT once (a host or a test may have it in use already) and this runner's
-- keys; without it the fixed keys work: F11 record, F12 end, Escape next
command SQ.LoadKeys
   local tLib, tErr
   put empty into sKeysApp
   put SQ.Projects() & "/" & kKeybindsLib into tLib
   try
      if "LIB_USER_KEYBINDS" is not among the lines of the stacksInUse then
         if there is not a file tLib then exit SQ.LoadKeys
         start using stack tLib
      end if
      Keys.Load "SequentialRunner", SQ.Projects() & "/" & kKeybindsFile
      if the result is empty then put "SequentialRunner" into sKeysApp
   catch tErr
      put empty into sKeysApp
   end try
end SQ.LoadKeys

-- the front script asks: what does this key do here? record, end_recording, next, or empty.
-- pMods: empty = the modifiers held now; else given ("Shift", "Ctrl,Shift"; "none"): tests.
-- A held modifier the keys file does not name is ignored (Shift is "run" in games: Shift+F11 still records).
function SQ.KeyAction pKey, pMods
   local tAct, tErr
   if sKeysApp is not empty then
      try
         if pMods is empty then
            put Keys.Action(pKey, sKeysApp) into tAct
         else
            put Keys.ActionWith(pKey, pMods, sKeysApp) into tAct
         end if
         if tAct is empty then put Keys.ActionWith(pKey, empty, sKeysApp) into tAct
      catch tErr
         put empty into tAct
      end try
      if tAct is not empty then return tAct
      if pKey is 65307 then return "next"         -- the way out, whatever a file says
      return empty
   end if
   switch pKey
      case 65307
         return "next"
      case 65480
         return "record"
      case 65481
         return "end_recording"
   end switch
   return empty
end SQ.KeyAction

function SQ.KeyWords pAction
   local tKeys, tErr
   if sKeysApp is not empty then
      try
         put Keys.Words(Keys.KeysOf(pAction, sKeysApp)) into tKeys
      catch tErr
      end try
   end if
   if tKeys is not empty then return tKeys
   if pAction is "record" then return "F11"
   if pAction is "end_recording" then return "F12"
   return "Escape"
end SQ.KeyWords

function SQ.KeysApp
   return sKeysApp
end SQ.KeysApp

-------------------------------------------------------------------- recording (F11 / F12)
-- F11: off -> on (a new recording) -> paused -> on ...
command SQ.RecToggle
   local tEx, tOK, tErr
   if sRunning is not true or sNow is empty then exit SQ.RecToggle
   set the itemDel to tab
   put (item 1 of sNow is "example") into tEx
   set the itemDel to ","
   switch sRec
      case "on"
         put "paused" into sRec
         add the milliseconds - sRecSince to sRecOnMS
         SQ.GrabStop
         SQ.Note "recording " & sRecN & " paused"
         break
      case "paused"
         put "on" into sRec
         put the milliseconds into sRecSince
         SQ.Note "recording " & sRecN & " on again"
         if tEx then
            put the milliseconds - kGrabMS into sExLastMS
         else
            SQ.Grab
         end if
         break
      default
         if tEx then
            -- the bridge makes this GIF (msf_gif): it refuses with no raylib window or when the example
            -- records a GIF of its own (core_screen_recording, Ctrl+R)
            put false into tOK
            try
               put xt3d_GifBegin() into tOK
            catch tErr
               put false into tOK
            end try
            if tOK is not true then
               SQ.Note "a recording could not start: the bridge's GIF maker said no (no raylib window, or the example records one itself)"
               SQ.Bar "This raylib example cannot be recorded now (no window, or it is recording a GIF itself)."
               exit SQ.RecToggle
            end if
            put true into sExGif
            put 0 into sExMissed
            put the milliseconds - kGrabMS into sExLastMS
         end if
         add 1 to sRecN
         put empty into sRecLog
         put 0 into sRecFrames
         put 0 into sRecOnMS
         put the milliseconds into sRecSince
         put "on" into sRec
         if tEx then
            put empty into sRecDir
            SQ.Note "recording " & sRecN & " on (raylib window: the bridge makes the GIF)"
         else
            put SQ.RecBase() & "_frames" into sRecDir
            if there is not a folder sRecDir then create folder sRecDir
            SQ.Note "recording " & sRecN & " on"
            SQ.Grab
         end if
   end switch
   SQ.RecBar
end SQ.RecToggle

-- F12 (or the item closing): this recording ends; the game keeps going
command SQ.RecEnd pWhy
   local tHead, tN
   if sRec is not "on" and sRec is not "paused" then exit SQ.RecEnd
   SQ.GrabStop
   if sRec is "on" then add the milliseconds - sRecSince to sRecOnMS
   put "off" into sRec
   if pWhy is empty then put "F12" into pWhy
   SQ.Note "recording " & sRecN & " ended (" & pWhy & "), " & sRecFrames & " pictures"
   set the itemDel to tab
   put "# " & item 1 of sNow & ":" && item 2 of sNow & ", recording " & sRecN & return & \
         "# " & SQ.Stamp() & ", " & sRecFrames & " pictures in " & round(sRecOnMS / 1000, 1) & " s on, " & SQ.RecFPS() & " a second" & return & \
         "# ms (since the item started)" & tab & "what (key down/up = the rawKey code, click/release = button at x,y in the window)" & return into tHead
   set the itemDel to ","
   put textEncode(tHead & sRecLog, "UTF-8") into URL ("binfile:" & SQ.RecBase() & ".txt")
   put empty into sRecLog
   if sExGif is true then
      SQ.ExGifEnd
   else if sRecFrames > 0 then
      SQ.MakeGif
   end if
   SQ.RecBar
end SQ.RecEnd

-- RUNNER_LOGS/<run>/NN_<name>_NN (no extension)
function SQ.RecBase
   set the itemDel to tab
   return sRunDir & "/" & format("%02d", sAt) & "_" & item 2 of sNow & "_" & format("%02d", sRecN)
end SQ.RecBase

command SQ.RecBar
   local tText
   set the itemDel to tab
   put sAt & "/" & the number of lines of sOrder & ":" && item 2 of sNow into tText
   set the itemDel to ","
   switch sRec
      case "on"
         put "   REC " & format("%02d", sRecN) & " (" & SQ.KeyWords("record") & ": pause, " & SQ.KeyWords("end_recording") & ": end)" after tText
         break
      case "paused"
         put "   REC " & format("%02d", sRecN) & " PAUSED (" & SQ.KeyWords("record") & ": go on, " & SQ.KeyWords("end_recording") & ": end)" after tText
         break
      default
         put "   " & sRecN & " recorded (" & SQ.KeyWords("record") & ": record; Escape: next)" after tText
   end switch
   SQ.Bar tText
end SQ.RecBar

function SQ.RecState
   return sRec & "," & sRecN & "," & sRecFrames
end SQ.RecState

-- pictures a second really taken (a grab is sent kGrabMS after the last one ENDED, so it is under 10)
function SQ.RecFPS
   if sRecOnMS <= 0 or sRecFrames <= 0 then return 1000 / kGrabMS
   return max(1, round(sRecFrames * 1000 / sRecOnMS, 2))
end SQ.RecFPS

-- one picture of the game's card while the recording is on
command SQ.Grab
   local tW, tH, tErr
   put empty into sGrabMsg
   if sRec is not "on" or sRunning is not true then exit SQ.Grab
   if sWindow is not empty and there is a stack sWindow and the mode of stack sWindow > 0 then
      put the width of stack sWindow into tW
      put the height of stack sWindow into tH
      if tW > 0 and tH > 0 then
         put round(tH * kGrabW / tW / 2) * 2 into tH
         try
            export snapshot from card 1 of stack sWindow at size kGrabW, tH to file (sRecDir & "/f_" & format("%05d", sRecFrames + 1) & ".png") as PNG
            add 1 to sRecFrames
         catch tErr
         end try
      end if
   end if
   send "SQ.Grab" to stack "SequentialRunner" in kGrabMS milliseconds
   put the result into sGrabMsg
end SQ.Grab

command SQ.GrabStop
   if sGrabMsg is not empty then cancel sGrabMsg
   put empty into sGrabMsg
end SQ.GrabStop

-- the frames -> one GIF, by ffmpeg in the background (Windows); the frames go once the GIF is made
function SQ.GifCommand pBase, pFPS
   local tDir, tGif, tVf, tErr
   if pFPS is not a number or pFPS <= 0 then put 1000 / kGrabMS into pFPS
   put pBase & "_frames" into tDir
   put pBase & ".gif" into tGif
   put pBase & "_gif_error.txt" into tErr      -- ffmpeg's own words; removed once the GIF is made
   replace "/" with "\" in tDir
   replace "/" with "\" in tGif
   replace "/" with "\" in tErr
   -- -reinit_filter 0: the engine saves a few-colour picture in a colour-table PNG, the rest in full colour;
   -- without it ffmpeg kept only one kind (CrossTraffic 3 Dec: 6 frames of 48)
   put "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" into tVf
   return "cmd.exe /c ffmpeg -y -loglevel error -framerate " & pFPS & " -reinit_filter 0 -i " & quote & tDir & "\f_%05d.png" & quote & \
         " -vf " & quote & tVf & quote & " " & quote & tGif & quote & " 2> " & quote & tErr & quote & \
         " && rmdir /s /q " & quote & tDir & quote & " && del " & quote & tErr & quote
end SQ.GifCommand

command SQ.MakeGif
   local tCmd, tErr, tWhy
   put SQ.GifCommand(SQ.RecBase(), SQ.RecFPS()) into tCmd
   if the platform is not "Win32" then
      SQ.Note "GIF not made here (needs Windows ffmpeg): " & tCmd
      exit SQ.MakeGif
   end if
   try
      put SQ.StartWin(tCmd) into tWhy
      SQ.Note "GIF being made: " & SQ.LastPart(SQ.RecBase()) & ".gif" & \
            " (process: " & tWhy & ") command: " & tCmd
   catch tErr
      SQ.Note "GIF could not start: " & line 1 of tErr
   end try
end SQ.MakeGif

-------------------------------------------------------------------- raylib examples (tube k1-03)
-- the raylib key numbers of record and end_recording, from the same keybinds (F11 = 300, F12 = 301);
-- Escape stays raylib's own: it closes the example window, and the runner goes on to the next item
command SQ.ExKeysLoad
   local tAct, tKeys, tOne, tPart, tMods, tName, tCode, tErr
   put empty into sExKeys
   repeat for each item tAct in "record,end_recording"
      put empty into tKeys
      if sKeysApp is not empty then
         try
            put Keys.KeysOf(tAct, sKeysApp) into tKeys
         catch tErr
            put empty into tKeys
         end try
      end if
      if tKeys is empty then
         if tAct is "record" then put "F11" into tKeys
         else put "F12" into tKeys
      end if
      replace "|" with return in tKeys
      repeat for each line tOne in tKeys
         put empty into tMods
         put empty into tName
         replace "+" with return in tOne
         repeat for each line tPart in tOne
            put word 1 to -1 of tPart into tPart
            if tPart is "Ctrl" or tPart is "Control" then
               put "C" after tMods
            else if tPart is "Alt" or tPart is "Option" then
               put "A" after tMods
            else if tPart is "Shift" then
               put "S" after tMods
            else
               put tPart into tName
            end if
         end repeat
         put empty into tCode
         try
            put Keys.Raylib(tName) into tCode
         catch tErr
            put empty into tCode
         end try
         if tCode is empty and tName is "F11" then put 300 into tCode
         if tCode is empty and tName is "F12" then put 301 into tCode
         if tCode is a number then put tAct & tab & tCode & tab & tMods & return after sExKeys
      end repeat
   end repeat
   delete the last char of sExKeys
end SQ.ExKeysLoad

function SQ.ExKeys
   return sExKeys
end SQ.ExKeys

-- the runner's action pressed in the raylib window this frame (raylib's IsKeyPressed: once a press).
-- Only the modifiers a key names must be held; others are ignored (as in the games: Shift+F11 still records)
function SQ.ExKeyNow
   local tLine, tAct, tErr
   set the itemDel to tab
   repeat for each line tLine in sExKeys
      try
         if xt3d_IsKeyPressed(item 2 of tLine) is true and SQ.ExModsHeld(item 3 of tLine) then
            put item 1 of tLine into tAct
         end if
      catch tErr
      end try
      if tAct is not empty then exit repeat
   end repeat
   set the itemDel to ","
   return tAct
end SQ.ExKeyNow

function SQ.ExModsHeld pMods
   if pMods contains "C" and not (xt3d_IsKeyDown(341) is true or xt3d_IsKeyDown(345) is true) then return false
   if pMods contains "A" and not (xt3d_IsKeyDown(342) is true or xt3d_IsKeyDown(346) is true) then return false
   if pMods contains "S" and not (xt3d_IsKeyDown(340) is true or xt3d_IsKeyDown(344) is true) then return false
   return true
end SQ.ExModsHeld

-- from the front script, every frame of an example, after it drew and before EndDrawing (the only time
-- the screen can be read: after EndDrawing the buffer is swapped)
command SQ.ExFrame
   local tAct, tMS, tErr
   if sRunning is not true or sNow is empty then exit SQ.ExFrame
   set the itemDel to tab
   if item 1 of sNow is not "example" then
      set the itemDel to ","
      exit SQ.ExFrame
   end if
   set the itemDel to ","
   put SQ.ExKeyNow() into tAct
   if tAct is "record" then
      SQ.RecToggle
   else if tAct is "end_recording" then
      SQ.RecEnd
   end if
   if sRec is "on" and sExGif is true then
      put the milliseconds into tMS
      if tMS - sExLastMS >= kGrabMS then
         try
            -- shown for the time since the last picture (centiseconds): the GIF plays at the real speed
            if xt3d_GifFrame(max(1, round((tMS - sExLastMS) / 10))) is true then
               add 1 to sRecFrames
            else
               add 1 to sExMissed
               if sExMissed is 1 then SQ.Note "recording " & sRecN & ": the bridge skipped a picture (the window changed size since F11?); more may follow"
            end if
         catch tErr
         end try
         put tMS into sExLastMS
      end if
   end if
   SQ.ExMark
end SQ.ExFrame

-- REC / PAUSED in the raylib window's top right corner, drawn after the picture: never in the GIF
command SQ.ExMark
   local tX, tText, tErr
   if sRec is "on" then
      put "REC " & format("%02d", sRecN) into tText
   else if sRec is "paused" then
      put "PAUSED " & format("%02d", sRecN) into tText
   else
      exit SQ.ExMark
   end if
   set the itemDel to tab
   if item 2 of sNow is among the items of kExNoMark then
      set the itemDel to ","
      exit SQ.ExMark
   end if
   set the itemDel to ","
   try
      put xt3d_GetScreenWidth() - 130 into tX
      xt3d_DrawRectangle tX - 8, 6, 128, 28, 0,0,0,160
      if sRec is "on" then xt3d_DrawCircle tX + 6, 20, 7, 230,41,55,255
      xt3d_DrawText tText, tX + 18, 11, 20, 255,255,255,255
   catch tErr
   end try
end SQ.ExMark

-- F12, Escape or the example closing: the bridge writes the GIF (NN_<name>_NN.gif) and forgets it
command SQ.ExGifEnd
   local tGif, tBytes, tErr
   put false into sExGif
   put SQ.RecBase() & ".gif" into tGif
   if the platform is "Win32" then replace "/" with "\" in tGif
   if sRecFrames <= 0 then put empty into tGif           -- nothing taken: thrown away
   try
      put xt3d_GifEnd(tGif) into tBytes
   catch tErr
      put "error: " & line 1 of tErr into tBytes
   end try
   if tGif is empty then
      SQ.Note "no pictures were taken: no GIF"
   else if tBytes is a number and tBytes > 0 then
      SQ.Note "GIF written by the bridge: " & SQ.LastPart(SQ.RecBase()) & ".gif, " & sRecFrames & " pictures, " & tBytes & " bytes"
   else
      SQ.Note "the bridge could not write the GIF (" & tBytes & "): " & tGif
   end if
   if sExMissed > 0 then SQ.Note "recording " & sRecN & ": " & sExMissed & " pictures skipped by the bridge"
end SQ.ExGifEnd

-- raylib's own F12 screenshots (screenshot000.png ...) of this example, in the run's folder: give them the
-- item's name, so the next example's screenshots never mix with them
command SQ.ExShots
   local tFiles, tF, tNew, tErr
   set the itemDel to tab
   put sRunDir & "/" & format("%02d", sAt) & "_" & item 2 of sNow & "_" into tNew
   set the itemDel to ","
   try
      put files(sRunDir) into tFiles
   catch tErr
      exit SQ.ExShots
   end try
   filter tFiles with "screenshot*.png"
   repeat for each line tF in tFiles
      try
         rename file (sRunDir & "/" & tF) to (tNew & tF)
         SQ.Note "raylib's own F12 screenshot kept: " & SQ.LastPart(tNew & tF)
      catch tErr
      end try
   end repeat
end SQ.ExShots
