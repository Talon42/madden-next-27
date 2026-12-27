#pragma once
enum class TextureKind:unsigned char{None,Portrait,Circle,Icon,Backdrop};
inline TextureKind TextureKindFor(const void* quad){
 if(!quad)return TextureKind::None;
 __try{
  auto p=static_cast<const uint8_t*>(quad);
  if(!(p[0]&2)||(p[0]&8))return TextureKind::None;
  unsigned m=U16(p+4),g=U16(p+6);
  if(g==3&&AllowedMember(m))return TextureKind::Portrait;
  if(g==11){
   if(m==132)return TextureKind::Circle;
   if(m>=134&&m<=138)return TextureKind::Icon;
   if(m==139)return TextureKind::Backdrop;
  }
 }__except(EXCEPTION_EXECUTE_HANDLER){}
 return TextureKind::None;
}
