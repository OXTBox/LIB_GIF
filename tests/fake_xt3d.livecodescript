script "FakeXt3d"
-- A pretend xt3d bridge for t_runner_raylib.txt: no raylib, no window. Keys are pressed by putting raylib
-- numbers into gPressed (each press is seen once, like raylib's IsKeyPressed in one frame); gDown = held keys.
global gWin, gClose, gPressed, gDown, gGifOn, gGifCs, gInDraw, gOutside, gDrawn, gFrames

function xt3d_Version
   return "fake"
end xt3d_Version

command xt3d_InitWindow pW, pH, pTitle
   put true into gWin
   put false into gClose
end xt3d_InitWindow

command xt3d_ClearWindowState pFlags
end xt3d_ClearWindowState

command xt3d_CloseWindow
   put false into gWin
end xt3d_CloseWindow

function xt3d_IsWindowReady
   return gWin is true
end xt3d_IsWindowReady

function xt3d_WindowShouldClose
   return gClose is true
end xt3d_WindowShouldClose

command xt3d_BeginDrawing
   put true into gInDraw
   add 1 to gFrames
end xt3d_BeginDrawing

command xt3d_EndDrawing
   put false into gInDraw
end xt3d_EndDrawing

command xt3d_ClearBackground r, g, b, a
end xt3d_ClearBackground

command xt3d_DrawText pText, x, y, s, r, g, b, a
   put pText & "|" after gDrawn
end xt3d_DrawText

command xt3d_DrawRectangle x, y, w, h, r, g, b, a
end xt3d_DrawRectangle

command xt3d_DrawCircle x, y, rad, r, g, b, a
end xt3d_DrawCircle

function xt3d_GetScreenWidth
   return 800
end xt3d_GetScreenWidth

function xt3d_IsKeyPressed pKey
   local tN
   put itemOffset(pKey, gPressed) into tN
   if tN is 0 then return false
   delete item tN of gPressed
   return true
end xt3d_IsKeyPressed

function xt3d_IsKeyDown pKey
   return pKey is among the items of gDown
end xt3d_IsKeyDown

function xt3d_GifBegin
   if gGifOn is true or gWin is not true then return false
   put true into gGifOn
   put empty into gGifCs
   return true
end xt3d_GifBegin

function xt3d_GifFrame pCs
   if gGifOn is not true then return false
   if gInDraw is not true then add 1 to gOutside
   put pCs & "," after gGifCs
   return true
end xt3d_GifFrame

function xt3d_GifEnd pFile
   local tData
   if gGifOn is not true then return -1
   put false into gGifOn
   if pFile is empty then return 0
   put "GIF89a fake " & gGifCs into tData
   put tData into url ("binfile:" & pFile)
   return the number of bytes of tData
end xt3d_GifEnd
