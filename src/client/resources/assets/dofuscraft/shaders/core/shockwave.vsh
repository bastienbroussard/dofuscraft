#version 150

in vec3 Position;
in vec2 UV0;

out vec2 texCoord0;

void main() {
    // the quad covers the screen and is already given in clip space (-1 to 1)
    gl_Position = vec4(Position.xy, 0.0, 1.0);
    texCoord0 = UV0;
}
