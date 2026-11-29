#version 150

// copy of the rendered world
uniform sampler2D Sampler0;

// ring, in screen coordinates: Center in 0..1, Radius and Thickness in screen heights
uniform vec2 Center;
uniform float Radius;
uniform float Thickness;
// largest offset of the image, in screen heights
uniform float Strength;
// screen width / height
uniform float AspectRatio;

in vec2 texCoord0;

out vec4 fragColor;

void main() {
    vec2 delta = texCoord0 - Center;
    delta.x *= AspectRatio;
    float dist = length(delta);
    // 0 in the middle of the ring, -1 and 1 on its inner and outer edges
    float ring = (dist - Radius) / Thickness;

    if (abs(ring) >= 1.0 || dist < 0.00001) {
        fragColor = vec4(texture(Sampler0, texCoord0).rgb, 1.0);
        return;
    }

    // strongest in the middle of the ring, nothing on its edges
    float profile = 1.0 - ring * ring;
    profile *= profile;

    // sampling closer to the center magnifies what is behind the ring, like hot air
    vec2 offset = delta / dist * Strength * profile;
    offset.x /= AspectRatio;

    // a little chromatic aberration on the ring
    float red = texture(Sampler0, texCoord0 - offset * 1.25).r;
    float green = texture(Sampler0, texCoord0 - offset).g;
    float blue = texture(Sampler0, texCoord0 - offset * 0.75).b;
    fragColor = vec4(red, green, blue, 1.0);
}
